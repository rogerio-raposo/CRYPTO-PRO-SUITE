"""Run against pinned offline source_contract plus its fixture tests from Data Feed.
PYTHONPATH=code/engine:legacy:code:<datafeed-contract-dir> python code/cross_repo_rehearsal.py
No data access. Generated ZIPs deliberately sparse; never real source evidence.
"""
from source_contract import plan,fixture_cell,bounds,HOUR,sha,canonical,jsonl,validate_eligibility
from test_source_contract import fixture
from datafeed_consumer import verify_rehearsal_packet
from phase_control_d1002 import scope
from copy import deepcopy
from pathlib import Path
import sys

def main():
    p=plan("VAL")[0];a=p["asset"]
    archives={m["month"]:fixture(a,m["month"],[bounds(m["month"])[0]+j*HOUR for j in range(24) if j!=5]) for m in p["archives"]}
    r=fixture_cell("VAL",a,p["segment"],archives)
    result=verify_rehearsal_packet(r,"VAL",a,p["segment"])
    assert result["status"]=="REHEARSAL_VERIFIED_GAPS_UNADJUDICATED"
    for complete in (False,True):
        x=deepcopy(r);v=x["derived"]["4h"]
        row=next(row for row in v["audit"] if row["complete"]==complete and (complete or row["open"] is None))
        row["open"]="999";v["audit_sha256"]=sha(jsonl(v["audit"]));x["manifest"]["derived"]["4h"]["audit_sha256"]=v["audit_sha256"]
        m=x["manifest"];m["manifest_sha256"]=sha(canonical({k:v for k,v in m.items() if k!="manifest_sha256"}))
        try:verify_rehearsal_packet(x,"VAL",a,p["segment"]);raise AssertionError("accepted falsified audit")
        except ValueError as e:print("forged audit blocked:",e)
    n=0
    for phase in ("DEV","VAL","HOLDOUT"):
        for cell in plan(phase):
            for tf in ("4h","1d"):
                w=scope(phase)[cell["asset"],tf,cell["segment"]]
                assert (w.start_us,w.end_us)==(cell["start_us"],cell["end_us"]);n+=1
    if len(sys.argv)==2:print(validate_eligibility(Path(sys.argv[1]).read_bytes()))
    print("calendar cells",n,"PASS; packet",result)
if __name__=="__main__":main()
