"""Read-only CP173/174 analytical-input binding. No selection/real replay entry."""
import io,json,gzip,zipfile,pathlib,sys
from decimal import Decimal
from expanded_scope import scope
from scored_metrics import validate_records
from adjudicate_cp174 import PIN,MANIFEST,RUN,RULES,canonical,sha,need
ADJ_ARCHIVE="f0499691f750b245ceede3c58b3bae694b85118ac5bc7d9559d12d56cc1bbd99"
ADJ_PIN="d1b368a27c60f911af9da847814a5244180ebe08406cfb8a43f9d1bf50c5d0de"
EXPERIMENT="ASSET-P1-D1-EXPANDED-001"
MODE="REAL_DEV_PREPARATION_ONLY"
def read_pinned(path,pin):
    b=path.read_bytes()
    need(sha(b)==pin,"artifact pin")
    return b
def scope_digest(key,rows):
    return sha(canonical(dict(experiment=EXPERIMENT,mode=MODE,phase="DEV",cell=list(key),rows=rows)))
def verify_cell(key,source,declared):
    w=scope("DEV").get(key);need(w is not None,"scope")
    a,tf,s=key;rows=source["rows"];cov=source["coverage"]
    need((declared["asset"],declared["timeframe"],declared["segment"])==key,"cell identity")
    need((declared["start_us"],declared["end_us"],declared["prefix_start_us"])==(w.start_us,w.end_us,w.start_us-90*86400000000),"window")
    need(rows and len(rows)==declared["analytical"]["rows"] and source["sha256"]==scope_digest(key,rows),"row identity")
    for row in rows:
        need((row["instrument"],row["timeframe"],row["dataset_version"],row["complete"],row["data_origin"],row["source_timeframe"])==(a,tf,declared["dataset_version"],True,"DERIVED","1h"),"real provenance")
        need(not row["missing_native_open_times_us"] and "MISSING_INTERVAL" not in row["data_quality_flags"],"incomplete")
        vals=[Decimal(row[k]) for k in ("open","high","low","close")]
        o,h,l,c=vals
        need(all(v.is_finite() and v>0 for v in vals) and l<=min(o,c)<=max(o,c)<=h,"OHLC contract")
    grouped=validate_records(rows,w)
    islands={i:dict(prefix_bars=sum(r["open_time_us"]<w.start_us for r in b),scored_bars=sum(r["open_time_us"]>=w.start_us for r in b)) for i,b in grouped}
    need(len(grouped)==len(declared["islands"]),"island count")
    for (i,b),d in zip(grouped,declared["islands"]):
        need(i==d["id"] and b[0]["open_time_us"]==d["start_us"] and b[-1]["interval_end_us"]==d["end_us"] and islands[i]=={k:d[k] for k in ("prefix_bars","scored_bars")},"island span")
    sc=sum(i["scored_bars"] for i in islands.values());pre=sum(i["prefix_bars"] for i in islands.values())
    need(sc==declared["score_kept"] and pre==declared["prefix_kept"] and cov==dict(expected=declared["score_expected"],score_kept=sc,missing=declared["score_lost"],islands=islands),"actual coverage")
    need(sha(b"".join(canonical(r) for r in rows))==declared["analytical"]["canonical_sha256"],"canonical analytical identity")
    return w

def load(prepared,adjudication):
    prepared_bytes=read_pinned(prepared,PIN);adjudication_bytes=read_pinned(adjudication,ADJ_ARCHIVE)
    with zipfile.ZipFile(io.BytesIO(adjudication_bytes)) as z:
        raw=z.read("adjudication.json");need(sha(raw)==ADJ_PIN,"adjudication pin")
        adj=json.loads(raw)
    need((adj["experiment"],adj["phase"],adj["prepared_package_sha256"],adj["manifest_sha256"],adj["source_run_id"],adj["approved_rules"],adj["status"])==(EXPERIMENT,"DEV",PIN,MANIFEST,RUN,RULES,"ADJUDICATED_COMPLETE_BUCKETS_ONLY_PREPARATION") and adj["formal_execution_authorized"] is False and adj["execution_frozen"] is False and adj["formal_signature"] is False,"adjudication scope")
    cells={};refs=[]
    with zipfile.ZipFile(io.BytesIO(prepared_bytes)) as z:
        raw=z.read("prepared/manifest.json");need(sha(raw)==MANIFEST,"manifest pin");m=json.loads(raw)
        need(m["experiment"]==EXPERIMENT and m["phase"]=="DEV" and m["run_id"]==RUN and m["formal_execution_authorized"] is False,"preparation identity")
        roster={(r["plan"]["asset"],tf,r["plan"]["segment"]):(r,d) for r in m["cells"] for tf,d in r["derived"].items()}
        for d in adj["cells"]:
            key=(d["asset"],d["timeframe"],d["segment"]);need(key not in cells and key in roster,"duplicate/foreign cell")
            r,refs_m=roster[key];need(d["disposition"]=="ADMISSIBLE_COMPLETE_BUCKETS_ONLY" and d["dataset_version"]==r["dataset_version"] and d["audit"]==refs_m["audit"] and d["analytical"]==refs_m["analytical"] and sha(canonical(r["missing_native_open_times_us"]))==d["missing_native_sha256"],"adjudication and manifest binding")
            f=d["analytical"];b=z.read("prepared/"+f["path"]);need(len(b)==f["stored_bytes"] and sha(b)==f["stored_sha256"],"object pin")
            raw=gzip.decompress(b);need(sha(raw)==f["canonical_sha256"],"canonical object pin")
            rows=[json.loads(x) for x in raw.splitlines()]
            cov=dict(expected=d["score_expected"],score_kept=d["score_kept"],missing=d["score_lost"],islands={v["id"]:{k:v[k] for k in ("prefix_bars","scored_bars")} for v in d["islands"]})
            source=dict(rows=rows,sha256=scope_digest(key,rows),coverage=cov)
            verify_cell(key,source,d)
            cells[key]=source;refs.append(dict(cell=list(key),scoped_sha256=source["sha256"],analytical_sha256=f["canonical_sha256"],coverage=cov))
    need(set(cells)==set(roster)==set(scope("DEV")),"exact roster")
    context=dict(kind="READ_ONLY_ADMISSION_EVIDENCE",experiment=EXPERIMENT,mode=MODE,phase="DEV",formal_execution_authorized=False,prepared_sha256=PIN,manifest_sha256=MANIFEST,adjudication_sha256=ADJ_PIN,adjudication_archive_sha256=ADJ_ARCHIVE,input_roster_sha256=sha(canonical(sorted(refs,key=lambda v:v["cell"]))),cells=refs)
    return cells,context

def formal_entry(*a,**kw):raise RuntimeError("FORMAL_EXECUTION_DISABLED_CP175")
if __name__=="__main__":
    c,ctx=load(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
    pathlib.Path(sys.argv[3]).write_bytes(canonical(ctx))
    print("ADMISSION ONLY",len(c),sum(len(v["rows"]) for v in c.values()),ctx["input_roster_sha256"])
