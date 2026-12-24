"""Strict boundary, duplicate suppression, frozen reference and gap controls."""
import unittest
from itertools import product
from decimal import Decimal as D
from unittest.mock import patch
from d1_structure import build_structure,ENGINE_ID
from d1_swings import Swing
from d1_runner import run_profile
from structural_units import causal_prefix,candle,B,Q,M
from synthetic_gate import read_spec,generate,detectors,TF_US
from test_structural import SPEC

def execute(rows,swings,q,b,m,change_at):
    # ATR changes *after* activation, so neither break nor reclaim buffer may drift.
    with patch("d1_structure.wilder_atr",side_effect=lambda bars,n:[D(1) if i<change_at else D(7) for i in range(len(bars))]):
        return build_structure(rows,[s for s in swings if s.confirmation_index<len(rows)],equality_q=q,break_b=b,trend_m=m)

def append_close(rows,tf,close,wick):
    rows.append(candle(tf,len(rows),close,close+wick,close-wick,close))

def sequence(rows,tf,p,buf,sign):
    # raw wick twice, at exact break boundary, strict break, exact return
    # boundary, strict return, repeated break/return (must not duplicate).
    start=len(rows)
    for close,wick in [(p,D(1)),(p,D(1)),(p+sign*buf,D(1)),(p+sign*(buf+D(".01")),D(".1")),
                       (p-sign*buf,D(".1")),(p-sign*(buf+D(".01")),D(".1")),
                       (p+sign*(buf+D(".02")),D(".1")),(p-sign*(buf+D(".02")),D(".1"))]:
        append_close(rows,tf,close,wick)
    return start

def range_prefix(tf):
    rows=[];swings=[]
    for _ in range(48):append_close(rows,tf,D(105),D(".5"))
    for k,p in (("HIGH",D(110)),("LOW",D(100)),("HIGH",D(110)),("LOW",D(100))):
        i=len(rows);sign=1 if k=="HIGH" else -1
        c=p-sign*D(".2");append_close(rows,tf,c,D(".2"))
        append_close(rows,tf,p-sign*D(".3"),D(".1"))
        swings.append(Swing(k,i,rows[i]["open_time_us"],str(p),i+1,rows[i+1]["interval_end_us"],"UNIT","UNIT"))
    return rows,swings

class TestLifecycle(unittest.TestCase):
    def test_range_both_directions_all_settings(self):
        self.assertEqual(ENGINE_ID,"ASSET-P1-D1-002-STRUCTURE-DF01-LIFECYCLE-R01")
        for tf,q,b,m,kind in product(TF_US,Q,B,M,("HIGH","LOW")):
            rows,swings=range_prefix(tf);p=D(110 if kind=="HIGH" else 100);sign=1 if kind=="HIGH" else -1
            activation=len(rows)-1;start=sequence(rows,tf,p,D(b),sign)
            r=execute(rows,swings,q,b,m,start)
            self.assertEqual(r.regime_by_bar[activation],"RANGE")
            rid=f"RANGE-{kind}-{activation}"
            events=[e for e in r.events if e.reference_id==rid]
            self.assertEqual([(e.bar_index-start,e.event_type) for e in events],[(0,"BREACH"),(3,"PCSB"),(5,"RECLAIM")])
            self.assertTrue(all(D(e.buffer)==D(b) and D(e.reference_price)==p and e.timestamp_us==rows[e.bar_index]["interval_end_us"] for e in events))
            self.assertEqual(r.regime_by_bar[start+2],"RANGE")
            self.assertEqual(r.regime_by_bar[start+3:],("TRANSITION",)*5)

    def test_protected_both_directions_all_settings(self):
        spec=read_spec(SPEC)
        for tf,q,b,m,fid in product(TF_US,Q,B,M,("F1","F3")):
            rows,swings=causal_prefix(tf,fid);activation=len(rows)
            first=spec["unit_fixtures"][fid]["candles"][0]
            rows.append(candle(tf,len(rows),first["o"],first["h"],first["l"],first["c"]))
            corr=swings[-1];p=D(corr.price);sign=1 if corr.kind=="HIGH" else -1
            start=sequence(rows,tf,p,D(b),sign)
            r=execute(rows,swings,q,b,m,start)
            rid=f"PROTECTED-{corr.kind}-{corr.extremum_index}-{activation}"
            events=[e for e in r.events if e.reference_id==rid]
            self.assertEqual([(e.bar_index-start,e.event_type) for e in events],[(0,"BREACH"),(3,"COUNTER_STRUCTURAL_BREAK"),(5,"RECLAIM")])
            self.assertTrue(all(D(e.buffer)==D(b) and D(e.reference_price)==p and e.timestamp_us==rows[e.bar_index]["interval_end_us"] for e in events))
            self.assertEqual(r.regime_by_bar[start:start+3],("TREND_UP" if fid=="F1" else "TREND_DOWN",)*3)
            self.assertEqual(r.regime_by_bar[start+3:],("TRANSITION",)*5)
            generic=f"SW-{corr.kind}-{corr.extremum_index}-{corr.confirmation_index}"
            self.assertFalse(any(e.reference_id==generic and e.bar_index>=start for e in r.events))

    def test_pending_range_not_transferred_across_gap(self):
        spec=read_spec(SPEC);fam=next(x for x in spec["families"] if x["id"]=="S6")
        f=generate(spec,fam,spec["variants"][0],"4h")
        d=next(detectors("4h")); cfg={"q":".25","b":"0","m":"2"}
        first=list(f.candles[:132]); second=[dict(c,analysis_island_id="AFTER_GAP") for c in f.candles[135:]]
        r=run_profile(first+second,profile_id="UNIT",detector=d,structural=cfg)
        self.assertTrue(any(e["reference_id"]=="RANGE-HIGH-98" and e["event_type"]=="PCSB" for e in r["islands"][0]["events"]))
        self.assertFalse(any(e["reference_id"]=="RANGE-HIGH-98" and e["event_type"]=="RECLAIM" for e in r["islands"][0]["events"]))
        self.assertEqual(r["islands"][1],run_profile(second,profile_id="UNIT",detector=d,structural=cfg)["islands"][0])
        self.assertEqual(r["islands"][1]["regime_by_bar"][0],"INDETERMINATE")

if __name__=="__main__":unittest.main()
