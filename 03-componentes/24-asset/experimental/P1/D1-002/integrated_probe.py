"""Limited synthetic integration probe, not the DEV structural grid.

Uses first canonical registry detector per method / timeframe and q=.25,b=0,m=2.
Tests regime deadline and observed transitions; unit oracle and active-reference
completeness are NOT certified by this probe.
"""
import argparse,json
from pathlib import Path
from itertools import product
from synthetic_gate import read_spec,generate,detectors,TF_US
from d1_runner import run_profile, assert_no_cross_island_objects

def probe(spec):
    rows=[]
    for tf in TF_US:
        selected={}
        for d in detectors(tf):
            selected.setdefault(d["method"],d)
        for method,d in selected.items():
            for fam,var in product(spec["families"],spec["variants"]):
                f=generate(spec,fam,var,tf)
                r=run_profile(f.candles,profile_id="SYNTHETIC_PROBE",detector=d,structural={"q":".25","b":"0","m":"2"})
                assert_no_cross_island_objects(r)
                results=r["islands"]
                assert all(len(i["regime_by_bar"])==i["bar_count"] for i in results)
                assert all((c["previous_regime"],c["new_regime"]) not in {("TREND_UP","TREND_DOWN"),("TREND_DOWN","TREND_UP")} for i in results for c in i["regime_changes"])
                issues=[]
                if f.mode=="CLEAR":
                    i=results[0]; regimes=i["regime_by_bar"]
                    expected="TREND_DOWN" if fam["id"]=="S2" else "RANGE" if fam["id"]=="S3" else "TREND_UP"
                    deadline=f.warmup+fam["regime_deadline_anchor"]*f.leg
                    if regimes[deadline]!=expected: issues.append("DEADLINE")
                    if fam["id"]=="S3" and any(x in {"TREND_UP","TREND_DOWN"} for x in regimes[deadline:]): issues.append("DIRECTIONAL_AFTER_RANGE_DEADLINE")
                    if fam["id"]=="S4" and not any(x["action"].startswith("PROMOTE:") and x["bar_index"]>regimes.index("TREND_UP") for x in i["protected_swings"] if "TREND_UP" in regimes): issues.append("NO_CONTINUATION_PROMOTION")
                    if fam["id"]=="S5":
                        deadline2=f.warmup+fam["opposite_deadline_anchor"]*f.leg
                        if regimes[deadline2]!="TREND_DOWN": issues.append("OPPOSITE_DEADLINE")
                        if "TRANSITION" not in regimes[deadline:deadline2+1]: issues.append("NO_TRANSITION")
                elif fam["id"]=="S7":
                    if any(x in {"TREND_UP","TREND_DOWN"} for x in results[0]["regime_by_bar"][f.warmup:]): issues.append("DIRECTIONAL_AMBIGUOUS")
                elif fam["id"]=="S8":
                    if len(results)!=2 or results[1]["regime_by_bar"][0]!="INDETERMINATE": issues.append("RESET")
                rows.append({"timeframe":tf,"detector":d,"fixture":f.name,"issues":issues,"run_sha256":r["run_sha256"]})
    return rows
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--spec",required=True);p.add_argument("--output",required=True)
    a=p.parse_args()
    rows=probe(read_spec(a.spec))
    Path(a.output).write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n")
    print("probe_rows",len(rows),"with_issues",sum(bool(r["issues"]) for r in rows))
    for r in rows:
        if r["issues"]: print(r["timeframe"],r["detector"],r["fixture"],r["issues"])
if __name__=="__main__": main()
