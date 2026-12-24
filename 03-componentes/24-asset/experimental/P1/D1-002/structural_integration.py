"""Synthetic technical integration only: fixed first registry detector per
family/timeframe from increment 01, all 18 structural configurations.
No DEV selection and no claim of the full integrated gate."""
import argparse,json
from pathlib import Path
from itertools import product
from collections import Counter
from synthetic_gate import read_spec,generate,detectors,TF_US,evaluate
from structural_units import Q,B,M,ENGINE_ID
from reference_audit import audit
from d1_runner import run_profile,assert_no_cross_island_objects,split_analysis_islands
from causal_validation import _objects_visible_through,assert_future_timestamp_audit

def run(f,d,q,b,m):
    if ENGINE_ID!="ASSET-P1-D1-002-STRUCTURE-DF01-LIFECYCLE-R01": raise RuntimeError("D1-002 engine identity mismatch")
    return run_profile(f,profile_id="SYNTHETIC_INTEGRATION",detector=d,structural={"q":q,"b":b,"m":str(m)})

def case(spec,tf,d,fam,var,q,b,m):
    f=generate(spec,fam,var,tf)
    r=run(f.candles,d,q,b,m);islands=r["islands"]
    assert_no_cross_island_objects(r);assert_future_timestamp_audit(r,list(f.candles))
    issues=[]
    # Technical prefix checkpoints: first closed bar, warmup, mid, penultimate.
    for n in sorted({1,f.warmup,len(f.candles)//2,len(f.candles)-1}):
        prefix=run(f.candles[:n],d,q,b,m)
        if len(prefix["islands"]) != len(split_analysis_islands(f.candles[:n])):issues.append(f"PREFIX_ISLAND_COUNT_{n}")
        for part,full in zip(prefix["islands"],islands):
            if part["analysis_island_id"]!=full["analysis_island_id"]:issues.append(f"PREFIX_ISLAND_ID_{n}")
            if _objects_visible_through(part,part["bar_count"]-1)!=_objects_visible_through(full,part["bar_count"]-1):issues.append(f"PREFIX_{n}")
    for i in islands:
        if any((x["previous_regime"],x["new_regime"]) in {("TREND_UP","TREND_DOWN"),("TREND_DOWN","TREND_UP")} for x in i["regime_changes"]):issues.append("DIRECT_FLIP")
    k=fam["id"]; i=islands[0];g=i["regime_by_bar"]; w=f.warmup;L=f.leg
    if f.mode=="CLEAR":
        if evaluate(f,d)["gate"]!="PASS":issues.append("DETECTOR_GATE")
        deadline=w+fam["regime_deadline_anchor"]*L
        expected="TREND_DOWN" if k=="S2" else "RANGE" if k=="S3" else "TREND_UP"
        if g[deadline]!=expected:issues.append("REGIME_DEADLINE")
        if k in ("S1","S4") and "TREND_DOWN" in g[w:]:issues.append("SPURIOUS_DOWN")
        if k=="S2" and "TREND_UP" in g[w:]:issues.append("SPURIOUS_UP")
        if k=="S3" and any(x in ("TREND_UP","TREND_DOWN") for x in g[deadline:]):issues.append("DIRECTIONAL_RANGE")
        if k=="S4":
            if not any(p["action"].startswith("PROMOTE:") and "TREND_UP" in g[:p["bar_index"]] for p in i["protected_swings"]):issues.append("NO_CONTINUATION_PROMOTION")
            if any(e["event_type"]=="COUNTER_STRUCTURAL_BREAK" for e in i["events"]):issues.append("COUNTER_BREAK_CLEAN_UP")
        if k=="S5":
            reverse=w+11*L; end=w+fam["opposite_deadline_anchor"]*L
            if "TREND_DOWN" in g[w:reverse+1]:issues.append("EARLY_DOWN")
            if g[end]!="TREND_DOWN":issues.append("OPPOSITE_DEADLINE")
            if "TRANSITION" not in g[reverse:end+1]:issues.append("NO_TRANSITION")
            for e in i["events"]:
                if e["event_type"]=="COUNTER_STRUCTURAL_BREAK" and not any(ch["bar_index"]==e["bar_index"] and ch["new_regime"]=="TRANSITION" for ch in i["regime_changes"]):issues.append("PS_BREAK_NO_TRANSITION")
    if k=="S7" and any(x in ("TREND_UP","TREND_DOWN") for x in g[w:]):issues.append("AMBIGUOUS_DIRECTION")
    if k=="S8":
        for idx,(iid,bars) in enumerate(split_analysis_islands(f.candles)):
            separate=run(bars,d,q,b,m)["islands"][0]
            if separate!=islands[idx]:issues.append("ISLAND_STATE_BRIDGE")
    details=[audit(bars,part,b) for part,(_,bars) in zip(islands,split_analysis_islands(f.candles))]
    if any(a["missing"] or a["extra"] or a["issues"] for a in details):issues.append("REFERENCE_AUDIT")
    return dict(tf=tf,detector=d,fixture=f.name,q=q,b=b,m=m,issues=issues,reference_audit=details,run_sha256=r["run_sha256"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--spec",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    spec=read_spec(a.spec); records=[]
    for tf in TF_US:
        ds={}
        for d in detectors(tf):ds.setdefault(d["method"],d)
        for d,fam,var,q,b,m in product(ds.values(),spec["families"],spec["variants"],Q,B,M):
            records.append(case(spec,tf,d,fam,var,q,b,m))
    Path(a.output).write_text(json.dumps(records,indent=2,sort_keys=True)+"\n")
    print("runs",len(records),"issues",sum(bool(r["issues"]) for r in records),"counts",Counter(x for r in records for x in r["issues"]))
    audits=[a for r in records for a in r["reference_audit"]]
    print("audit islands",len(audits),"expected",sum(a["expected"] for a in audits),"actual",sum(a["actual"] for a in audits),"lifecycle",Counter(x["kind"] for a in audits for x in a["diagnostics"]))
    for r in records:
        if r["issues"]:
            print("first issue",r["tf"],r["detector"],r["fixture"],r["q"],r["b"],r["m"],r["issues"],r["reference_audit"]);break
if __name__=="__main__":main()
