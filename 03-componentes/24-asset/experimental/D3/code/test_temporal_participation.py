"""Twenty CP144 synthetic cases. No real records or network."""
import json
import sys
import unittest
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from decimal import Decimal, localcontext

from temporal_participation import (Identity, Profile, State, InputError,
                                    consume, DURATIONS, ratio_string)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "P0" / "code"))
from replay import CausalReplay, canonical_json_bytes, sha256_bytes

I = Identity("SYNTH", "SYNTH-VENUE", "SPOT", "BASE", "QUOTE", "4h",
             "SYNTH-SRC", "S1", "FIXTURE", "V1", "quote_volume", "QUOTE")
P = Profile(5, "SYNTH-CP144", "CANDIDATE", "CP145", "W5")
D = DURATIONS[I.timeframe]


def candle(index, selected_value, identity=I, **changes):
    dur = DURATIONS[identity.timeframe]
    return dict(open_time_us=index*dur, interval_end_us=(index+1)*dur,
                instrument=identity.instrument, timeframe=identity.timeframe,
                analysis_island_id="I1", complete=True, p0_admissible=True,
                volume_quality="RELIABLE", quality_flags=[], data_origin="DERIVED",
                evidence_ref=f"SYNTH-{index}", open="100", high="110", low="90",
                close="105", **{identity.field: selected_value}) | changes


def advance(s, index, selected_value, identity=I, **changes):
    r = candle(index, selected_value, identity, **changes)
    return consume(s, r, identity, r["interval_end_us"])


def warm(values=(100,)*5, identity=I, profile=P):
    s = State(profile)
    for i, v in enumerate(values):
        s, out = advance(s, i, v, identity)
        assert out["reason"] == "WARMUP" and out["prior_count"] == i
        assert out["ratio"] is None
    return s


class ParticipationCases(unittest.TestCase):
    def check(self, out, baseline, ratio, relation, reason="OK", count=5):
        self.assertEqual((out["baseline"], out["ratio"], out["relation"], out["reason"],
                          out["prior_count"]), (baseline, ratio, relation, reason, count))

    def test_T01_warmup(self):
        s, o = advance(warm([100]*4), 4, 100)
        self.check(o, None, None, None, "WARMUP", 4)
        self.check(advance(s, 5, 100)[1], "100", "1.000000000000", "EQUAL")

    def test_T02_normal(self):
        s, o = advance(warm(), 5, 100)
        self.check(o, "100", "1.000000000000", "EQUAL")
        self.assertEqual(s.history[-1], (5*D, 6*D, "100"))
        self.assertEqual(o["identity"]["field"], "quote_volume")

    def test_T03_above(self):
        self.check(advance(warm(), 5, 200)[1], "100", "2.000000000000", "ABOVE")

    def test_T04_below(self):
        self.check(advance(warm(), 5, 50)[1], "100", "0.500000000000", "BELOW")

    def test_T05_zero(self):
        s, o = advance(warm(), 5, 0, quality_flags=["ZERO_WARNING"])
        self.check(o, "100", "0.000000000000", "BELOW")
        self.assertEqual((o["current"], o["quality_flags"], s.history[-1][2]),
                         ("0", ["ZERO_WARNING"], "0"))

    def test_T06_outlier(self):
        prior = [100]*4+[1000]
        s = warm(prior)
        self.assertIn("1000", [x[2] for x in s.history])
        self.check(advance(s, 5, 100)[1], "100", "1.000000000000", "EQUAL")
        mean = Fraction(sum(prior), len(prior))
        self.assertEqual(mean, 280)
        self.assertEqual(ratio_string(Fraction(100)/mean), "0.357142857143")

    def test_T07_current_outlier(self):
        s, o = advance(warm(), 5, 1000)
        self.check(o, "100", "10.000000000000", "ABOVE")
        self.check(advance(s, 6, 100)[1], "100", "1.000000000000", "EQUAL")

    def test_T08_zero_baseline(self):
        for v in [200, 0]:
            with self.subTest(v=v):
                s, o = advance(warm([0,0,0,100,100]), 5, v)
                self.check(o, "0", None, None, "ZERO_BASELINE")
                self.assertEqual(s.history[-1][2], str(v))

    def test_T09_even(self):
        p = replace(P, window=4, parameter="W4")
        self.check(advance(warm([10,20,30,40], profile=p), 4, 50)[1],
                   "25", "2.000000000000", "ABOVE", count=4)
        with localcontext() as ctx:
            ctx.prec = 2
            s = warm(["0.001","0.002","0.003","0.004"], profile=p)
            self.check(advance(s, 4, "0.005")[1], "0.0025", "2.000000000000", "ABOVE", count=4)

    def test_T10_scale(self):
        for scale in [1,10]:
            s = warm([v*scale for v in [10,20,30,40,50]])
            self.check(advance(s,5,60*scale)[1], str(30*scale), "2.000000000000", "ABOVE")

    def test_T11_missing(self):
        s,o = advance(warm(),5,None,volume=999)
        self.check(o,None,None,None,"MISSING_VOLUME")
        self.assertEqual(s.history, ())
        for i in range(6,11):
            s,o = advance(s,i,100)
            self.check(o,None,None,None,"WARMUP",i-6)
        self.check(advance(s,11,100)[1],"100","1.000000000000","EQUAL")

    def test_T12_invalid(self):
        for v in [-1,"NaN","Infinity","malformed",0.1,True]:
            with self.subTest(v=v):
                s,o = advance(warm(),5,v)
                self.check(o,None,None,None,"INVALID_VOLUME")
                self.assertEqual(s.history,())
                self.assertIsNone(o["current"])
        s,o=advance(warm(),5,200,volume_quality="UNRELIABLE")
        self.check(o,None,None,None,"UNRELIABLE_VOLUME")
        self.assertEqual(s.history,())
        s,o=advance(warm(),5,200,quality_flags=["EXTREME"])
        self.check(o,"100","2.000000000000","ABOVE")
        self.assertEqual(o["quality_flags"],["EXTREME"])

    def test_T13_gap(self):
        for idx, change, cause in [(6,{},"GAP"),(5,{"analysis_island_id":"I2"},"ISLAND"),
                                   (5,{"explicit_gap":True},"GAP")]:
            s,o=advance(warm(),idx,200,**change)
            self.check(o,None,None,None,"WARMUP",0)
            self.assertIn(cause,o["reset_causes"])
            self.assertEqual(len(s.history),1)
            follow={"analysis_island_id":"I2"} if cause=="ISLAND" else {}
            for j in range(idx+1,idx+5):
                s,o=advance(s,j,200,**follow)
                self.assertEqual(o["reason"],"WARMUP")
            self.check(advance(s,idx+5,200,**follow)[1],"200","1.000000000000","EQUAL")
        s,o=advance(warm(),6,None)
        self.assertEqual(o["reset_causes"],["GAP","MISSING_VOLUME"])
        self.assertEqual(s.history,())

    def test_T14_identity(self):
        base=replace(I,field="volume",unit="BASE")
        for identity in [I,replace(base,venue="OTHER"),replace(base,source="OTHER"),
                         replace(base,source_segment="S2"),replace(base,timeframe="1d"),
                         replace(base,data_version="V2")]:
            idx=5 if identity.timeframe=="4h" else 1
            s,o=advance(warm(identity=base),idx,200,identity)
            self.check(o,None,None,None,"WARMUP",0)
            self.assertIn("IDENTITY",o["reset_causes"])
            self.assertEqual(len(s.history),1)
        a,b=warm(),warm(identity=base)
        self.assertEqual(advance(a,5,None,volume=999)[1]["reason"],"MISSING_VOLUME")
        self.assertEqual(advance(b,5,200,base)[1]["ratio"],"2.000000000000")

    def test_T15_unfinished(self):
        s=warm()
        for r,t in [(candle(5,200,complete=False),6*D),(candle(5,200),6*D-1)]:
            self.assertEqual(consume(s,r,I,t),(s,None))
        self.check(advance(s,5,200)[1],"100","2.000000000000","ABOVE")

    def test_T16_replay_restart(self):
        rows=[candle(i,v) for i,v in enumerate([100]*5+[100,200,50,0,1000,100])]
        rows.append(candle(11,9999,complete=False))
        def run(records, restart=False):
            replay=CausalReplay(records)
            s=State(P)
            outputs=[]
            while (batch:=replay.next_batch()) is not None:
                for row in batch.records:
                    s,o=consume(s,row,I,batch.replay_timestamp_us)
                    outputs.append(o)
                if restart and replay.next_batch_index==6:
                    cp=json.loads(canonical_json_bytes(replay.checkpoint(s.snapshot())))
                    replay=CausalReplay(records)
                    snapshot=replay.restore(cp)
                    with self.assertRaises(InputError):
                        State.restore(snapshot,replace(P,window=4),I)
                    with self.assertRaises(InputError):
                        State.restore(snapshot,P,replace(I,venue="OTHER"))
                    s=State.restore(snapshot,P,I)
                    self.assertEqual(canonical_json_bytes(s.snapshot()),canonical_json_bytes(snapshot))
            return outputs
        first=run(rows)
        self.assertEqual(len(first),11)
        digest=lambda x: sha256_bytes(canonical_json_bytes(x))
        self.assertEqual(digest(first),digest(run(rows)))
        self.assertEqual(digest(first),digest(run(rows,True)))
        extended=run(rows+[candle(12,999999),candle(13,1)])
        self.assertEqual(first,extended[:len(first)])

    def test_T17_contract(self):
        s=warm()
        for row in [candle(4,200),candle(3,200),
                    candle(5,200,open_time_us=5*D+1),candle(5,200,instrument="OTHER"),
                    candle(5,200,p0_admissible=False),candle(5,200,complete=None),
                    candle(5,200,analysis_island_id=""),candle(5,200,evidence_ref="")]:
            before=s.snapshot()
            with self.assertRaises(InputError):
                consume(s,row,I,row["interval_end_us"])
            self.assertEqual(s.snapshot(),before)
        with self.assertRaises(InputError):
            replace(I,source="")
        with self.assertRaises(InputError):
            replace(I,field="volume",unit="QUOTE")
        self.check(advance(s,5,200)[1],"100","2.000000000000","ABOVE")

    def test_T18_adaptation(self):
        s=warm()
        for i in range(5,9):
            s,o=advance(s,i,300)
            self.check(o,"100" if i<8 else "300",
                       "3.000000000000" if i<8 else "1.000000000000",
                       "ABOVE" if i<8 else "EQUAL")

    def test_T19_direction(self):
        s=warm()
        a=advance(s,5,200,close="105")[1]
        b=advance(s,5,200,close="95")[1]
        self.assertEqual(a,b)
        self.assertNotIn("direction",a)

    def test_T20_rounding(self):
        self.check(advance(warm([3]*5),5,1)[1],"3","0.333333333333","BELOW")
        o=advance(warm([10**13]*5),5,1)[1]
        self.check(o,str(10**13),"0.000000000000","BELOW")
        self.assertEqual(o["current"],"1")
        self.assertEqual(ratio_string(Fraction(1,2*10**12)),"0.000000000000")
        self.assertEqual(ratio_string(Fraction(3,2*10**12)),"0.000000000002")


if __name__=="__main__":
    unittest.main(verbosity=2)
