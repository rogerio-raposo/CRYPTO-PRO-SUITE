"""CP174: read-only gap adjudication, no detector imports or execution."""
import collections, gzip, hashlib, json, pathlib, sys, zipfile
H=3600000000
DAY=24*H
PIN="e50e37db43dab9b3ad0b0d6fe4bbcee21bc7936f9d474a5df09911b8ad3214b2"
MANIFEST="66707b574d043284ae439b9c3ff398abcdfc9e242b8ecbece3b28b8fa119803a"
RUN="c1730000000000000000000000000004"
ASSETS="BTCUSDT ETHUSDT SOLUSDT XRPUSDT BNBUSDT ADAUSDT DOTUSDT UNIUSDT THETAUSDT LTCUSDT LINKUSDT BCHUSDT".split()
BLOCKS={"C1":(1625097600000000,1635724800000000),"C2":(1635724800000000,1646092800000000)}
RULES=[
"Retain frozen common windows and immutable prepared dataset; no substitute venue or reacquisition.",
"Retain raw, checksums, audit and quarantine unchanged.",
"Admit verified complete buckets only; omit incomplete and absent buckets.",
"Reset all state and context at each island; no imputation, interpolation or bridging.",
"Apply frozen warm-up, metric-specific denominators, actual exposure and eligibility; insufficient support is NA/INCONCLUSIVE/HOLD as applicable.",
"This is not a claim of gap-free source or sufficient metric-specific evidence.",
"Do not compute real detector results or release DEV formal, VAL or HOLDOUT under this decision.",
"DF-QA-001 remains open and deferred for future Data Feed review."
]
def need(condition,reason):
    if not condition: raise ValueError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def read_rows(z,ref):
    b=z.read("prepared/"+ref["path"])
    need(len(b)==ref["stored_bytes"] and sha(b)==ref["stored_sha256"],"stored ref")
    raw=gzip.decompress(b);rows=[json.loads(x) for x in raw.splitlines()]
    need(sha(raw)==ref["canonical_sha256"] and len(rows)==ref["rows"],"canonical ref")
    return rows
def adjudicate_cell(plan,version,tf,step,missing,audit,analytical,coverage):
    start,end,prefix=(plan[k] for k in ("start_us","end_us","prefix_start_us"))
    need(prefix<start<end and all(x%step==0 for x in (prefix,start,end)),"window")
    need(missing==sorted(set(missing)) and all(prefix<=x<end and x%H==0 for x in missing),"native gaps")
    missing=set(missing)
    need([x["open_time_us"] for x in audit]==list(range(prefix,end,step)),"audit clock")
    eligible=[];islands=[];gaps=[];last=None
    for row in audit:
        t=row["open_time_us"];absent=sorted(missing.intersection(range(t,t+step,H)))
        need((row["dataset_version"],row["instrument"],row["timeframe"],row["interval_end_us"])==(version,plan["asset"],tf,t+step),"row scope")
        need(row["complete"] is (not absent) and row["missing_native_open_times_us"]==absent and row["observed_native_bars"]==step//H-len(absent),"completeness")
        if absent:
            gaps.append(t);continue
        if last is None or t!=last+step:
            iid=f"{version}-{tf}-I{len(islands)+1:03d}"
            islands.append(dict(id=iid,start_us=t,end_us=t+step,prefix_bars=0,scored_bars=0,first_scored_us=None))
        island=islands[-1];island["end_us"]=t+step
        if t<start:island["prefix_bars"]+=1
        else:
            island["scored_bars"]+=1
            if island["first_scored_us"] is None:island["first_scored_us"]=t
        eligible.append(row|{"analysis_island_id":island["id"]});last=t
    need(eligible==analytical,"not exactly complete buckets / islands")
    pre=sum(v["prefix_bars"] for v in islands);sc=sum(v["scored_bars"] for v in islands)
    exp=(end-start)//step;pexp=(start-prefix)//step
    need(coverage["islands"]=={v["id"]:{k:v[k] for k in ("prefix_bars","scored_bars")} for v in islands} and (coverage["expected"],coverage["score_kept"],coverage["missing"])==(exp,sc,exp-sc),"coverage disagreement")
    need(pre+sc+len(gaps)==pexp+exp and len(gaps)==pexp-pre+exp-sc,"exposure conservation")
    return dict(asset=plan["asset"],segment=plan["segment"],timeframe=tf,disposition="ADMISSIBLE_COMPLETE_BUCKETS_ONLY",dataset_version=version,prefix_start_us=prefix,start_us=start,end_us=end,missing_native_sha256=sha(canonical(sorted(missing))),missing_native_count=len(missing),missing_native_scored_count=sum(t>=start for t in missing),missing_bucket_open_times_us=gaps,score_expected=exp,score_kept=sc,score_lost=exp-sc,prefix_expected=pexp,prefix_kept=pre,prefix_lost=pexp-pre,density_support=coverage["density_support"],density_minimum=coverage["minimum_bars"],islands=islands,metric_specific_support="NOT_EVALUATED")
def summarize(cells):
    summary={}
    for tf in ("1d","4h"):
        cs=[c for c in cells if c["timeframe"]==tf]
        ints=[i for c in cs for i in c["islands"]];scored=[i for i in ints if i["scored_bars"]]
        first=[next(i["prefix_bars"] for i in c["islands"] if i["scored_bars"]) for c in cs]
        summary[tf]=dict(cells=len(cs),density_valid=sum(c["density_support"]=="VALID" for c in cs),**{k:sum(c[k] for c in cs) for k in ("score_expected","score_kept","score_lost","prefix_expected","prefix_kept","prefix_lost")},islands=len(ints),scored_islands=len(scored),scored_islands_with_no_prefix=sum(i["prefix_bars"]==0 for i in scored),first_scored_islands_without_prefix=sum(x==0 for x in first),prefix_first_scored_min=min(first),prefix_first_scored_max=max(first),score_bars_in_islands_without_prefix=sum(i["scored_bars"] for i in scored if i["prefix_bars"]==0),score_bars_in_islands_with_prefix=sum(i["scored_bars"] for i in scored if i["prefix_bars"]>0),longest_scored_island_meets_aggregate_minimum=sum(max(i["scored_bars"] for i in c["islands"])>=c["density_minimum"] for c in cs))
    return summary
def main(path,out):
    need(sha(path.read_bytes())==PIN,"package pin")
    with zipfile.ZipFile(path) as z:
        b=z.read("prepared/manifest.json");need(sha(b)==MANIFEST,"manifest pin")
        m=json.loads(b);r=json.loads(z.read("preparation-receipt.json"))
        need(m["run_id"]==r["run_id"]==RUN and r["manifest_sha256"]==MANIFEST and m["phase"]=="DEV" and m["formal_execution_authorized"] is False,"run scope")
        cells=[];roster=[]
        for c in m["cells"]:
            p=c["plan"];a,s=p["asset"],p["segment"]
            need(a in ASSETS and s in BLOCKS and p["phase"]=="DEV" and (p["start_us"],p["end_us"])==BLOCKS[s] and p["prefix_start_us"]==p["start_us"]-90*DAY,"roster")
            for tf,step in (("1d",DAY),("4h",4*H)):
                d=c["derived"][tf];cov=c["timeframes"][tf];roster.append((a,s,tf))
                x=adjudicate_cell(p,c["dataset_version"],tf,step,c["missing_native_open_times_us"],read_rows(z,d["audit"]),read_rows(z,d["analytical"]),cov)
                x.update(audit=d["audit"],analytical=d["analytical"]);cells.append(x)
        expected={(a,s,t) for a in ASSETS for s in BLOCKS for t in ("1d","4h")}
        need(len(roster)==len(expected) and set(roster)==expected,"exact roster")
    summary=summarize(cells)
    result=dict(kind="EXPANDED_DEV_PREPARATION_GAP_ADJUDICATION",status="ADJUDICATED_COMPLETE_BUCKETS_ONLY_PREPARATION",phase="DEV",experiment="ASSET-P1-D1-EXPANDED-001",source_run_id=RUN,prepared_package_sha256=PIN,manifest_sha256=MANIFEST,cp90_policy_blob="42d4c9a7e2cf57b0101ae962a15dcb18c4fdaa62",approved_rules=RULES,approval_reference="Owner response: Prossiga, to CP173 gap adjudication recommendation",formal_execution_authorized=False,execution_frozen=False,formal_signature=False,warmup="Frozen per-profile causal state and metric eligibility; prefix availability is descriptive; reset per island, no bridge, no metric support claim.",summary=summary,cells=cells)
    out.write_bytes(canonical(result));print(json.dumps(summary,indent=2))
if __name__=="__main__":main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
