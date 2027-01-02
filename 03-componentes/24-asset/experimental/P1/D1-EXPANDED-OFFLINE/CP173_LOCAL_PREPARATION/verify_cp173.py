"""Independent local readback, byte recompute and separate native/aggregation checks."""
import pathlib,sys,zipfile,json,gzip,io,csv,collections,statistics
from decimal import Decimal,localcontext
import expanded_real_preparation_cp173 as rp
from prepare_cp173 import read_raw,metadata,PREP_RUN,RAW_PIN
D=Decimal
H=3600000000
def load_rows(blob):
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:
        b=f.read(32*1024*1024+1)
    assert len(b)<=32*1024*1024
    return [json.loads(x) for x in b.splitlines()],b
def main():
    raw,_=read_raw(sys.argv[1]);meta=metadata(sys.argv[2]);p=pathlib.Path(sys.argv[3]);out=pathlib.Path(sys.argv[4])
    with zipfile.ZipFile(p) as z:
        names=z.namelist();assert len(names)==len(set(names))==123
        assert "preparation-receipt.json" in names
        receipt=json.loads(z.read("preparation-receipt.json"))
        assert receipt["run_id"]==PREP_RUN and receipt["raw_artifact_sha256"]==RAW_PIN and receipt["formal_execution_authorized"] is False
        assert receipt["late_close_pin"]==rp.LATE_CLOSE_PIN
        files={n.removeprefix("prepared/"):z.read(n) for n in names if n.startswith("prepared/")}
        assert len(files)==122 and sum(map(len,files.values()))==receipt["prepared_bytes"]
        assert receipt["inventory"]=={"prepared/"+n:{"sha256":rp.sha(b),"size":len(b)} for n,b in files.items()}
    exact=rp.verify_prepared(raw,meta,PREP_RUN,files,receipt["manifest_sha256"])
    m=json.loads(files["manifest.json"]);diag=json.loads(files["quality-diagnostics.json"])
    assert m["formal_execution_authorized"] is False
    # Independent source reconstruction from CSV (no CP173 parser/resampler).
    source=collections.defaultdict(dict);quarters=collections.Counter();seen=0
    prov={(x["asset"],x["month"]):x for x in m["archives"]}
    for r in rp.source_plan():
        a,mo=r["asset"],r["month"];zn,cn=rp.names(r);pr=prov[a,mo]
        assert rp.sha(raw[zn])==pr["archive_sha256"] and rp.sha(raw[cn])==pr["checksum_document_sha256"]
        q={x["source_row_number"]:x for x in pr["quarantined_rows"]}
        with zipfile.ZipFile(io.BytesIO(raw[zn])) as z:
            with z.open(zn[:-4]+".csv") as f:
                for i,row in enumerate(csv.reader(io.TextIOWrapper(f,encoding="utf-8",newline=""),strict=True),1):
                    seen+=1;t=int(row[0])*1000;c=int(row[6])*1000
                    if i in q:
                        x=q[i];assert rp.sha(rp.canonical(row))==x["source_row_sha256"] and (t,c)==(x["open_time_us"],x["source_close_time_us"])
                        reason=x["reason"]
                        if reason=="SOURCE_EARLY_CLOSE":assert t<c<t+H-1000
                        elif reason=="SOURCE_CLOSE_BEFORE_OPEN":assert c<t
                        else:assert reason=="SOURCE_LATE_CLOSE" and (a,mo,i,x["source_row_sha256"])==("SOLUSDT","2021-12",557,rp.LATE_CLOSE_PIN["row_sha256"])
                        quarters[reason]+=1;continue
                    assert c==t+H-1000 and t%H==0 and t not in source[a]
                    source[a][t]=(c,tuple(D(row[k]) for k in (1,2,3,4,5,7)),int(row[8]))
    assert seen==96060 and sum(len(x) for x in source.values())==96027 and sum(quarters.values())==33
    native_checked=0;audit_checked=0;analytical_checked=0;diagrefs=0
    all_cells=[]
    def checked(ref):
        b=files[ref["path"]];ar,un=load_rows(b)
        assert rp.sha(b)==ref["stored_sha256"] and len(b)==ref["stored_bytes"] and rp.sha(un)==ref["canonical_sha256"] and len(ar)==ref["rows"]
        return ar
    for cell in m["cells"]:
        a=cell["plan"]["asset"];block=cell["plan"]["segment"];start=cell["plan"]["prefix_start_us"];end=cell["plan"]["end_us"];score=cell["plan"]["start_us"];version=cell["dataset_version"]
        nat=checked(cell["native"]);by={x["open_time_us"]:x for x in nat}
        src={t:v for t,v in source[a].items() if start<=t<end}
        assert len(by)==len(nat) and set(by)==set(src)
        assert list(by)==sorted(by)
        for t,r in by.items():
            c,vals,trade=src[t]
            assert (r["instrument"],r["timeframe"],r["dataset_version"],r["data_origin"],r["source_close_time_us"],r["interval_end_us"],r["trade_count"])==(a,"1h",version,"NATIVE",c,t+H,trade)
            assert tuple(D(r[k]) for k in ("open","high","low","close","volume","quote_volume"))==vals
            assert r["data_quality_flags"]==(["ZERO_VOLUME"] if vals[4]==0 else [])
        native_checked+=len(nat)
        missing=sorted(set(range(start,end,H))-set(by));assert missing==cell["missing_native_open_times_us"]
        for tf,step in (("1d",24*H),("4h",4*H)):
            audit=checked(cell["derived"][tf]["audit"]);analytical=checked(cell["derived"][tf]["analytical"])
            assert [x["open_time_us"] for x in audit]==list(range(start,end,step))
            complete=[];last=None;island=0;islands=collections.defaultdict(lambda:{"prefix":0,"scored":0})
            with localcontext() as ctx:
                ctx.prec=80
                for x in audit:
                    t=x["open_time_us"];slots=list(range(t,t+step,H));absent=[u for u in slots if u not in src];vals=[src[u] for u in slots if u in src]
                    assert (x["instrument"],x["timeframe"],x["dataset_version"],x["interval_end_us"],x["data_origin"],x["source_timeframe"])==(a,tf,version,t+step,"DERIVED","1h")
                    assert x["complete"]==(not absent) and x["missing_native_open_times_us"]==absent and x["observed_native_bars"]==len(vals)
                    flags=set()
                    if absent:flags.add("MISSING_INTERVAL")
                    if any(v[1][4]==0 for v in vals):flags.add("ZERO_VOLUME")
                    assert x["data_quality_flags"]==sorted(flags)
                    if vals:
                        expected=(vals[0][1][0],max(v[1][1] for v in vals),min(v[1][2] for v in vals),vals[-1][1][3],sum(v[1][4] for v in vals),sum(v[1][5] for v in vals))
                        assert tuple(D(x[k]) for k in ("open","high","low","close","volume","quote_volume"))==expected
                        assert x["trade_count"]==sum(v[2] for v in vals)
                    else:assert all(x[k] is None for k in ("open","high","low","close","volume","quote_volume","trade_count"))
                    if not absent:
                        if last is None or t!=last+step:island+=1
                        key=f"{version}-{tf}-I{island:03d}";complete.append(x|{"analysis_island_id":key});last=t
                        islands[key]["scored" if t>=score else "prefix"]+=1
            assert complete==analytical
            audit_checked+=len(audit);analytical_checked+=len(analytical)
            scored=sum(v["scored"] for v in islands.values())
            all_cells.append(dict(asset=a,block=block,timeframe=tf,expected=(end-score)//step,scored=scored,
                                  islands=len(islands),scored_islands=sum(v["scored"]>0 for v in islands.values()),
                                  longest_scored_island=max(v["scored"] for v in islands.values()),
                                  scored_island_with_prefix=max((v["scored"] for v in islands.values() if v["prefix"]>0),default=0),
                                  prefix_bars_in_first_scored_island=next((v["prefix"] for v in islands.values() if v["scored"]>0),0)))
    assert len(all_cells)==48
    dref=m["diagnostics"];b=files[dref["path"]];assert rp.sha(b)==dref["stored_sha256"]==dref["canonical_sha256"] and len(b)==dref["stored_bytes"]
    result=dict(exact_verification=exact,raw_unique_rows=seen,valid_unique_rows=sum(len(v) for v in source.values()),
                quarantine_counts=dict(quarters),native_rows_checked=native_checked,audit_rows_checked=audit_checked,
                analytical_rows_checked=analytical_checked,checked_cells=48,prepared_artifact_sha256=rp.sha(p.read_bytes()),
                formal_execution_authorized=False,independent_aggregation_pass=True)
    (out/"verification.json").write_bytes(rp.canonical(result))
    (out/"cell-support.json").write_bytes(rp.canonical(all_cells))
    (out/"quality-diagnostics.json").write_bytes(files["quality-diagnostics.json"])
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
