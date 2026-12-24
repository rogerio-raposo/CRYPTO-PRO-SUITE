"""Synthetic F1-F3: causal prefix, injected swings and fixed ATR (unit only).

The production structural engine is not patched on disk. The test controls the
ATR comparator and supplies known confirmed swings, not regime or event state.
"""
from dataclasses import asdict
from decimal import Decimal as D
from itertools import product
from pathlib import Path
from unittest.mock import patch
import argparse,json
from d1_structure import build_structure, ENGINE_ID
from d1_swings import Swing,assert_swing_invariants
from synthetic_gate import read_spec,TF_US,ORIGIN

Q=("0.25","0.50","0.75")
B=("0","0.25","0.50")
M=(2,3)

def candle(tf,i,o,h,l,c):
    o,h,l,c=map(lambda x:D(str(x)),(o,h,l,c))
    assert 0<l<=min(o,c)<=max(o,c)<=h
    return dict(open=str(o),high=str(h),low=str(l),close=str(c),
                open_time_us=ORIGIN+i*TF_US[tf],interval_end_us=ORIGIN+(i+1)*TF_US[tf],
                timeframe=tf,analysis_island_id="UNIT",instrument="SYNTHETIC_ONLY",volume="1")

def causal_prefix(tf,fid):
    rows=[]; swings=[]
    def add(o,h,l,c):
        rows.append(candle(tf,len(rows),o,h,l,c))
    def add_point(kind,p):
        p=D(p)
        # Reflect around 100 for symmetric F3; confirmation follows extremum.
        if fid=="F3":
            kind="LOW" if kind=="HIGH" else "HIGH"; p=200-p
        i=len(rows)
        if kind=="HIGH":
            add(p-D(".2"),p,p-D(".4"),p-D(".2"))
            add(p-D(".3"),p-D(".1"),p-D(".5"),p-D(".3"))
        else:
            add(p+D(".2"),p+D(".4"),p,p+D(".2"))
            add(p+D(".3"),p+D(".5"),p+D(".1"),p+D(".3"))
        swings.append(Swing(kind,i,rows[i]["open_time_us"],str(p),i+1,rows[i+1]["interval_end_us"],
                            "UNIT","UNIT"))
    for _ in range(48): add(100, D("100.5"),D("99.5"),100)
    if fid=="F2":
        add_point("HIGH",110)
    else:
        for hi,lo in zip((102,104,106,108,110),(97,99,101,103,105)):
            add_point("HIGH",hi); add_point("LOW",lo)
    assert_swing_invariants(swings)
    return rows,swings

def run(rows,swings,q,b,m):
    if ENGINE_ID!="ASSET-P1-D1-002-STRUCTURE-DF01-LIFECYCLE-R01": raise RuntimeError("D1-002 engine identity mismatch")
    visible=[s for s in swings if s.confirmation_index<len(rows)]
    with patch("d1_structure.wilder_atr",side_effect=lambda bars,n:[D(1)]*len(bars)):
        return build_structure(rows,visible,equality_q=q,break_b=b,trend_m=m)

def check_case(spec,tf,fid,q,b,m):
    rows,swings=causal_prefix(tf,fid)
    start=len(rows)
    prefix=run(rows,swings,q,b,m)
    expected_regime={"F1":"TREND_UP","F2":"INDETERMINATE","F3":"TREND_DOWN"}[fid]
    assert prefix.regime_by_bar[-1]==expected_regime and (fid=="F2" or prefix.integrity_by_bar[-1]=="INTACT")
    target=swings[0] if fid=="F2" else swings[-2]
    correction=swings[-1]
    rid=f"SW-{target.kind}-{target.extremum_index}-{target.confirmation_index}"
    # No prior break of this reference; it is the newest confirmed swing of its type.
    assert not any(e.reference_id==rid and e.event_type in {"PCSB","CONTINUATION_BREAK","COUNTER_STRUCTURAL_BREAK"} for e in prefix.events)
    for c in spec["unit_fixtures"][fid]["candles"]:
        rows.append(candle(tf,len(rows), c["o"],c["h"],c["l"],c["c"]))
    result=run(rows,swings,q,b,m)
    # Full replay equal to earlier closed prefixes for all emitted objects.
    for n in range(start,len(rows)+1):
        partial=run(rows[:n],swings,q,b,m)
        assert partial.regime_by_bar==result.regime_by_bar[:n]
        assert partial.integrity_by_bar==result.integrity_by_bar[:n]
        for field,idx in (("events","bar_index"),("protected_swings","bar_index"),("regime_changes","bar_index"),("cycles","confirmation_index"),("relations","confirmation_index")):
            assert getattr(partial,field)==tuple(x for x in getattr(result,field) if getattr(x,idx)<n)
    def events(ref):
        return [(e.bar_index-start,e.event_type,D(e.reference_price),D(e.buffer)) for e in result.events if e.reference_id==ref and e.bar_index>=start]
    price=D(target.price); buffer=D(b)
    expected=[(0,"BREACH",price,buffer),(1,"PCSB",price,buffer),(2,"RECLAIM",price,buffer)] if fid=="F2" else [(0,"CONTINUATION_BREAK",price,buffer),(1,"RECLAIM",price,buffer)]
    assert events(rid)==expected,(fid,events(rid),expected)
    for e in result.events:
        assert e.timestamp_us==rows[e.bar_index]["interval_end_us"]
    if fid!="F2":
        promoted=[p for p in result.protected_swings if p.bar_index==start and p.action.startswith("PROMOTE:")]
        assert len(promoted)==1 and promoted[0].kind==correction.kind and D(promoted[0].price)==D(correction.price) and promoted[0].extremum_index==correction.extremum_index and D(promoted[0].buffer)==buffer
        protected_id=f"PROTECTED-{correction.kind}-{correction.extremum_index}-{start}"
        assert events(protected_id)==[(1,"COUNTER_STRUCTURAL_BREAK",D(correction.price),buffer)]
        assert result.regime_by_bar[start:start+2]==(expected_regime,"TRANSITION")
        assert result.integrity_by_bar[start:start+2]==("INTACT","BROKEN")
        cleared=[p for p in result.protected_swings if p.bar_index==start+1 and p.action=="CLEAR:COUNTER_STRUCTURAL_BREAK"]
        assert len(cleared)==1 and cleared[0].extremum_index==correction.extremum_index
        assert promoted[0].timestamp_us==rows[start]["interval_end_us"] and cleared[0].timestamp_us==rows[start+1]["interval_end_us"]
    # Diagnostics exclude unrelated prefix references; no requirement of other event multiplicity.
    return dict(timeframe=tf,fixture=fid,q=q,b=b,m=m,gate="PASS",events=[asdict(e) for e in result.events if e.bar_index>=start and (e.reference_id==rid or e.reference_id.startswith("PROTECTED-"))],
                protected=[asdict(p) for p in result.protected_swings if p.bar_index>=start],
                regimes=list(result.regime_by_bar[start:]),prefix_bars=start)

def main():
    p=argparse.ArgumentParser();p.add_argument("--spec",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    spec=read_spec(a.spec)
    rows=[check_case(spec,*args) for args in product(TF_US,("F1","F2","F3"),Q,B,M)]
    Path(a.output).write_text(json.dumps(rows,sort_keys=True,indent=2)+"\n")
    print("F1-F3 cases",len(rows),"PASS")
if __name__=="__main__":main()
