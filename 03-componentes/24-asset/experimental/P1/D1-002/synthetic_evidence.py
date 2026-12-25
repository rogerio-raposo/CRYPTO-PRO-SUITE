"""Independent synthetic evidence clock, DIAGNOSTIC ONLY (DF-01-CL02).
Neither evidence times nor signed differences change the frozen gate.
"""
from decimal import Decimal as D
from itertools import product
from pathlib import Path
from collections import Counter
import argparse,json
from synthetic_gate import read_spec,generate,detectors,TF_US,match_targets
from d1_runner import _detect
from structural_integration import run
from structural_units import Q,B,M

def evidence_index(f, target):
    kind,i,_,deadline=target
    sign=1 if kind=="LOW" else -1
    close=D(f.candles[i]["close"])
    threshold=D(f.wick)/100
    return next((j for j in range(i+1,min(deadline+1,len(f.candles)))
                 if sign*(D(f.candles[j]["close"])-close)>=threshold),None)

def swing_clock(f, swings):
    if f.mode!="CLEAR":return {"status":"NA_NO_MANDATORY_TARGETS","targets":[]}
    matches=dict(match_targets(f,swings))
    records=[]
    for k,t in enumerate(f.targets):
        kind,index,_,deadline=t
        e=evidence_index(f,t)
        s=swings[matches[k]] if k in matches else None
        c=s.confirmation_index if s is not None else None
        records.append({"kind":kind,"anchor":index,"evidence":e,"deadline":deadline,"confirmation":c,
                        "extremum_delay":None if s is None else c-s.extremum_index,
                        "evidence_delay":None if e is None or c is None else c-e,
                        "deadline_delay":None if c is None else c-deadline,
                        "status":"CENSORED_NO_EVIDENCE" if e is None else "UNMATCHED" if c is None else "MATCHED"})
    return {"status":"DIAGNOSTIC","terminal_anchor":"CENSORED","targets":records}

def regime_schedule(f,family,m):
    if f.mode!="CLEAR":return []
    if m not in (2,3):raise ValueError("m outside frozen grid")
    w,L=f.warmup,f.leg
    out=[]
    def stage(label,base,cycles,start,end):
        pairs=[]
        for j in range(base,base+2*(cycles+1),2):
            a,b=w+j*L,w+(j+1)*L
            x,y=D(f.candles[a]["close"]),D(f.candles[b]["close"])
            pairs.append((max(x,y),min(x,y)))
        for p,n in zip(pairs,pairs[1:]):
            if not all((y>x if label=="TREND_UP" else y<x if label=="TREND_DOWN" else y==x) for x,y in zip(p,n)):
                raise ValueError("constructed cycle does not support label")
        k=w+(base+2*cycles+1)*L
        target=next(t for t in f.targets if t[1]==k)
        e=evidence_index(f,target)
        if e is not None and e>end:raise ValueError("evidence outside stage")
        out.append({"label":label,"stage_start":start,"stage_end":end,"later_anchor":k,
                    "evidence":e,"constructed_cycles":cycles})
    key=family["id"];end=w+family["regime_deadline_anchor"]*L
    if key=="S3":stage("RANGE",1,1,w,end)
    else:
        stage("TREND_DOWN" if key=="S2" else "TREND_UP",1,m,w,end)
        if key=="S5":stage("TREND_DOWN",11,m,end+1,w+family["opposite_deadline_anchor"]*L)
    return out

def regime_clock(f,family,m,labels):
    if len(labels)!=len(f.candles):raise ValueError("label length mismatch")
    out=[]
    for r in regime_schedule(f,family,m):
        g=next((j for j in range(r["stage_start"],r["stage_end"]+1) if labels[j]==r["label"]),None)
        e=r["evidence"]
        out.append(r|{"first_label":g,"evidence_delay":None if g is None or e is None else g-e,
                      "status":"CENSORED_NO_EVIDENCE" if e is None else "CENSORED_NO_LABEL_BY_DEADLINE" if g is None else "OBSERVED"})
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("--spec",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    spec=read_spec(a.spec);sw=[];rg=[]
    for tf in TF_US:
        fixtures=[(g,generate(spec,g,v,tf)) for g,v in product(spec["families"],spec["variants"]) if g["mode"]=="CLEAR"]
        ds=list(detectors(tf));first={}
        for d in ds:
            first.setdefault(d["method"],d)
            for fam,f in fixtures:
                sw.append({"tf":tf,"detector":d,"fixture":f.name}|swing_clock(f,_detect(f.candles,d).swings))
        for d,(fam,f),q,b,m in product(first.values(),fixtures,Q,B,M):
            result=run(f.candles,d,q,b,m)
            rg.append({"tf":tf,"detector":d,"fixture":f.name,"q":q,"b":b,"m":m,
                       "stages":regime_clock(f,fam,m,result["islands"][0]["regime_by_bar"])})
    report={"scope":"synthetic diagnostic only; no candidate selection","swings":sw,"regimes":rg}
    Path(a.output).write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("swing_cases",len(sw),Counter(t["status"] for x in sw for t in x["targets"]))
    print("regime_cases",len(rg),Counter(t["status"] for x in rg for t in x["stages"]))
    for name,records in (("Swing",[t for x in sw for t in x["targets"]]),("Regime",[t for x in rg for t in x["stages"]])):
        delays=[t["evidence_delay"] for t in records if t["evidence_delay"] is not None]
        print(name,"early",sum(d<0 for d in delays),"equal",delays.count(0),"late",sum(d>0 for d in delays),"range",(min(delays),max(delays)))
if __name__=="__main__":main()
