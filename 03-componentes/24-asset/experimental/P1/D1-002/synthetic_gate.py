"""D1-002 technical validation, deterministic synthetic data only.

No acquisition, phase execution, profile selection or real candle inputs.
Legacy engines are imported from the pinned sibling legacy directory.
"""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
from itertools import product
import argparse
import json
from pathlib import Path
from collections import Counter
import hashlib

from d1_runner import _detect, split_analysis_islands
from d1_swings import assert_swing_invariants
from p1_profiles import M1_WINDOWS, M3_WINDOWS, M3_MULTIPLIERS, M3_ESTIMATORS

TF_US = {"4h": 14_400_000_000, "1d": 86_400_000_000}
ORIGIN = 946684800000000
SPEC_SHA = "3b7bc44595ebe098d18d4f6c2c66a4bfed68b71365bcb7dc572c065f000d7c49"
M2 = {"4h": ("0.025","0.04","0.09"), "1d": ("0.02","0.05","0.18")}

def read_spec(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SPEC_SHA:
        raise ValueError("Fixture identity mismatch")
    return json.loads(raw)

def detectors(tf):
    for w in M1_WINDOWS[tf]:
        yield {"method":"M1","window":w}
    for p in M2[tf]:
        yield {"method":"M2","percentage":p}
    for e,n,k in product(M3_ESTIMATORS,M3_WINDOWS,M3_MULTIPLIERS):
        yield {"method":"M3","estimator":e,"window":n,"multiplier":k}

def rounded(x):
    return (x+Fraction(1,2)).__floor__()

def money(ticks):
    return format(Decimal(ticks)/100, ".2f")

@dataclass(frozen=True)
class Fixture:
    name: str
    timeframe: str
    candles: tuple
    targets: tuple
    leg: int
    mode: str
    warmup: int
    wick: int

def generate(spec, family, variant, tf):
    warmup=spec["warmup_bars"]
    leg=variant["leg_bars"]
    wick=variant["wick_ticks"]
    amplitude=Fraction(variant["amplitude_num"],variant["amplitude_den"])
    fraction_anchors=[10000+(x-10000)*amplitude for x in family["anchors"]]
    if any(x.denominator!=1 for x in fraction_anchors):
        raise ValueError("nonintegral anchor")
    anchors=[int(x) for x in fraction_anchors]
    closes=[anchors[0]]*warmup
    for left,right in zip(anchors,anchors[1:]):
        closes.extend(rounded(Fraction(left)+(right-left)*Fraction(step,leg)) for step in range(leg))
    closes.append(anchors[-1])
    gap=warmup+family["gap_leg"]*leg+leg//2 if family["mode"]=="GAP" else None
    rows=[]
    for i,c in enumerate(closes):
        o=c if i==0 else rounded(Fraction(closes[i-1]+c,2))
        if i==gap: continue
        h,l=max(o,c)+wick,min(o,c)-wick
        assert 0<l<=min(o,c)<=max(o,c)<=h
        rows.append({"analysis_island_id":"I2" if gap is not None and i>gap else "I1",
                     "instrument":"SYNTHETIC_ONLY","timeframe":tf,
                     "open_time_us":ORIGIN+i*TF_US[tf],"interval_end_us":ORIGIN+(i+1)*TF_US[tf],
                     "open":money(o),"high":money(h),"low":money(l),"close":money(c),"volume":"1"})
    targets=[]
    if family["mode"]=="CLEAR":
        for j in range(1,len(anchors)-1):
            index=warmup+j*leg
            kind="HIGH" if anchors[j]>max(anchors[j-1],anchors[j+1]) else "LOW"
            if kind=="LOW" and not anchors[j]<min(anchors[j-1],anchors[j+1]):
                raise ValueError("clear anchor not local extremum")
            key=kind.lower()
            price=Decimal(rows[index][key])
            assert all(price>Decimal(rows[k][key]) if kind=="HIGH" else price<Decimal(rows[k][key]) for k in (index-1,index+1))
            targets.append((kind,index,price,index+leg))
    return Fixture(family["id"]+"-"+variant["id"],tf,tuple(rows),tuple(targets),leg,family["mode"],warmup,wick)

def match_targets(fixture, swings):
    # Chronological one-to-one DP: maximize valid deadline matches, then
    # minimize total index displacement, then price displacement.
    targets=fixture.targets
    @lru_cache(None)
    def solve(i,j):
        if i==len(targets) or j==len(swings): return (0,0,Decimal(0),())
        options=[solve(i+1,j),solve(i,j+1)]
        kind,idx,price,deadline=targets[i]
        s=swings[j]
        distance=abs(s.extremum_index-idx)
        delta=abs(Decimal(s.price)-price)
        if s.kind==kind and distance<=1 and delta<=Decimal(fixture.wick)/100 and s.extremum_index<=s.confirmation_index<=deadline:
            n,d,p,seq=solve(i+1,j+1)
            options.append((n+1,d+distance,p+delta,((i,j),)+seq))
        return min(options,key=lambda a:(-a[0],a[1],a[2],a[3]))
    return solve(0,0)[3]

def evaluate(fixture, detector):
    grouped=split_analysis_islands(fixture.candles)
    results=[]
    for island, candles in grouped:
        detected=_detect(candles,detector)
        assert_swing_invariants(detected.swings)
        for s in detected.swings:
            assert 0<=s.extremum_index<=s.confirmation_index<len(candles)
            assert s.extremum_open_us==candles[s.extremum_index]["open_time_us"]
            assert s.confirmation_end_us==candles[s.confirmation_index]["interval_end_us"]
        results.append(detected.swings)
    if fixture.mode=="GAP":
        assert len(grouped)==2
        assert grouped[1][1][0]["open_time_us"]-grouped[0][1][-1]["interval_end_us"]==TF_US[fixture.timeframe]
    elif len(grouped)!=1:
        raise AssertionError("unexpected island")
    row={"fixture":fixture.name,"mode":fixture.mode,"swings":sum(map(len,results))}
    if fixture.mode!="CLEAR":
        return row | {"gate":"DIAGNOSTIC_ONLY" if fixture.mode!="GAP" else "DETECTOR_ISLAND_BOUNDS_PASS"}
    swings=results[0]
    pair=match_targets(fixture,swings)
    matched={i for i,j in pair}
    used={j for i,j in pair}
    forbidden=[]
    # On a monotone leg, the opposite of that leg's terminal extrema
    # is forbidden away from the +/-1 endpoint matching allowance.
    # Endpoints A[0] and the terminal anchor are not required matches.
    for j,s in enumerate(swings):
        if j in used: continue
        x=s.extremum_index
        for kind,idx in [(t[0],t[1]) for t in fixture.targets]+[("LOW" if fixture.targets[-1][0]=="HIGH" else "HIGH",fixture.targets[-1][3])]:
            left=idx-fixture.leg
            if left+1<x<idx-1 and s.kind!=kind:
                forbidden.append(x)
    row.update(required=len(fixture.targets),matched=len(pair),missed=[fixture.targets[i][1] for i in range(len(fixture.targets)) if i not in matched],
               forbidden=forbidden,extra_scored=sum(j not in used and fixture.warmup<=s.extremum_index<fixture.targets[-1][1]+fixture.leg-1 for j,s in enumerate(swings)),
               delays=[swings[j].confirmation_index-swings[j].extremum_index for i,j in pair])
    return row | {"gate":"PASS" if len(pair)==len(fixture.targets) and not forbidden else "FAIL"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--spec",required=True)
    p.add_argument("--output",required=True)
    args=p.parse_args()
    spec=read_spec(args.spec)
    records=[]
    for tf in TF_US:
        fixtures=[generate(spec,f,v,tf) for f,v in product(spec["families"],spec["variants"])]
        for d in detectors(tf):
            rows=[evaluate(f,d) for f in fixtures]
            records.append({"timeframe":tf,"detector":d,"clear_gate":"PASS" if all(r["gate"]=="PASS" for r in rows if r["mode"]=="CLEAR") else "FAIL","fixtures":rows})
    summary=Counter(f'{r["timeframe"]}/{r["detector"]["method"]}/{r["clear_gate"]}' for r in records)
    payload={"scope":"synthetic detector technical diagnostic; not formal selection or phase run","spec_sha256":SPEC_SHA,"detectors":len(records),"evaluations":sum(len(r["fixtures"]) for r in records),"summary":dict(sorted(summary.items())),"records":records}
    Path(args.output).write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in payload.items() if k!="records"},indent=2))
if __name__=="__main__":
    main()
