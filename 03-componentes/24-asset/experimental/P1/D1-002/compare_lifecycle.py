"""Synthetic comparison against explicitly pinned old structural implementation."""
import argparse,importlib.util,sys,json,hashlib
from pathlib import Path
from unittest.mock import patch
from itertools import product
from collections import Counter
from synthetic_gate import read_spec,generate,detectors,TF_US
from structural_units import Q,B,M
from structural_integration import run
from d1_runner import run_profile
from d1_structure import ENGINE_ID

LEGACY_SHA256="9cfa86679849e2bb830d5f2d9eaeb1b311ee939944a235a830993183e3040a46"

def get_legacy(path):
    path=Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=LEGACY_SHA256:
        raise ValueError("legacy bytes differ from verified source")
    spec=importlib.util.spec_from_file_location("pinned_legacy_structure",path)
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod.build_structure

def compare(spec,legacy):
    result=[]
    for tf in TF_US:
        ds={}
        for d in detectors(tf):ds.setdefault(d["method"],d)
        for d,fam,var,q,b,m in product(ds.values(),spec["families"],spec["variants"],Q,B,M):
            f=generate(spec,fam,var,tf)
            new=run(f.candles,d,q,b,m)
            with patch("d1_runner.build_structure",legacy):old=run_profile(f.candles,profile_id="SYNTHETIC_INTEGRATION",detector=d,structural={"q":q,"b":b,"m":str(m)})
            issues=[];added=Counter()
            if len(new["islands"])!=len(old["islands"]):issues.append("ISLAND_COUNT")
            for a,z in zip(old["islands"],new["islands"]):
                if {k:v for k,v in a.items() if k not in ("events","result_sha256")}!={k:v for k,v in z.items() if k not in ("events","result_sha256")}:issues.append("NON_EVENT_OUTPUT_DIFFERENCE")
                def event(e):return tuple(sorted((k,v) for k,v in e.items() if k!="event_id"))
                before=Counter(event(e) for e in a["events"]);after=Counter(event(e) for e in z["events"])
                if before-after:issues.append("OLD_EVENT_REMOVED_OR_CHANGED")
                extra=after-before
                for token,n in extra.items():
                    e=dict(token);typ=e["event_type"];kind=e["reference_id"].split("-")[0]
                    if (kind,typ) not in {("RANGE","RECLAIM"),("PROTECTED","BREACH"),("PROTECTED","RECLAIM")}:issues.append("UNEXPECTED_ADDITION")
                    added[kind+"/"+typ]+=n
                # The preexisting events must also remain in the same relative order.
                residual=extra.copy();projected=[]
                for e in z["events"]:
                    t=event(e)
                    if residual[t]:residual[t]-=1
                    else:projected.append(t)
                if projected!=[event(e) for e in a["events"]]:issues.append("OLD_EVENT_ORDER_DIFFERENCE")
            result.append(dict(tf=tf,detector=d,fixture=f.name,q=q,b=b,m=m,issues=issues,added=dict(added)))
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--spec",required=True);p.add_argument("--legacy",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    rows=compare(read_spec(a.spec),get_legacy(a.legacy))
    Path(a.output).write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n")
    c=Counter()
    for r in rows:c.update(r["added"])
    print("comparisons",len(rows),"issues",sum(bool(r["issues"]) for r in rows),"added",c)
    for r in rows:
        if r["issues"]:print("first issue",r);break
if __name__=="__main__":main()
