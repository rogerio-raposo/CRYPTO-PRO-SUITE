import unittest,copy
from decimal import Decimal as D
from dataclasses import replace
from scored_metrics import *
from synthetic_gate import read_spec,generate,detectors
from test_structural import SPEC
from recurrence import Evidence,recurrence
from robust_reference import Cell,reference,excess,ASSETS,DEV_SEGMENTS
from d1_runner import _sha256

def data(tf="4h",family="S1",variant=0):
    spec=read_spec(SPEC); f=generate(spec,next(x for x in spec["families"] if x["id"]==family),spec["variants"][variant],tf)
    return list(f.candles),next(detectors(tf))

def run(rows,d,w):
    return replay(rows,w,profile_id="SYNTHETIC_METRIC",detector=d,structural={"q":".25","b":"0","m":"2"})

class TestScored(unittest.TestCase):
    def test_boundary_swing_and_prefix(self):
        rows,d=data();end=rows[-1]["interval_end_us"]
        whole=Window(rows[0]["open_time_us"],end,"4h")
        r=run(rows,d,whole)
        s=r["islands"][0]["swings"][1]; self.assertLess(s["extremum_index"],s["confirmation_index"])
        start=rows[s["confirmation_index"]]["open_time_us"]
        w=Window(start,end,"4h"); m=single(rows,r,w)
        expected=[x for x in r["islands"][0]["swings"] if x["confirmation_index"]>=s["confirmation_index"]]
        self.assertEqual(m["counts"]["confirmed_swings"],len(expected))
        self.assertEqual(m["counts"]["boundary_swings"],1)
        self.assertEqual(m["counts"]["interior_swings"],len(expected)-1)
        self.assertEqual(m["counts"]["scored_bars"],len(rows)-s["confirmation_index"])
        self.assertEqual(m["counts"]["prefix_bars_total"],s["confirmation_index"])
        self.assertEqual(m["metrics"]["SwingDensity"].numerator,len(expected))
        self.assertEqual(m["metrics"]["ConfirmationDelayMedian"].denominator,len(expected))
    def test_prefix_regime_and_protection_exposure(self):
        rows,d=data("4h","S4",1);w0=Window(rows[0]["open_time_us"],rows[-1]["interval_end_us"],"4h")
        r=run(rows,d,w0);i=r["islands"][0];p=next(x for x in i["protected_swings"] if x["action"].startswith("PROMOTE:"))
        lo=p["bar_index"]+1;w=Window(rows[lo]["open_time_us"],rows[-1]["interval_end_us"],"4h")
        m=single(rows,r,w)
        self.assertEqual(m["regimes"]["TREND_UP"],len(rows)-lo)
        self.assertEqual(m["counts"]["eligible_protected_bars"],len(rows)-lo)
        self.assertEqual(m["counts"]["missing_protected_bars"],0)
        self.assertEqual(m["metrics"]["ProtectedTurnover"].reason,"OK")
        self.assertEqual(m["episodes"][0]["left_censored"],True)
    def test_protection_support_and_no_promotion(self):
        rows,d=data("4h","S4",1)
        full=Window(rows[0]["open_time_us"],rows[-1]["interval_end_us"],"4h")
        r=run(rows,d,full); i=r["islands"][0]
        for n,expected in ((4,"INCONCLUSIVE"),(5,"VALID")):
            w=Window(rows[-n]["open_time_us"],full.end_us,"4h")
            m=single(rows,r,w)
            for key in ("ProtectedTurnover","MissingProtectedRate"):
                self.assertEqual(m["metrics"][key].denominator,n)
                self.assertEqual(m["metrics"][key].support,expected)
                self.assertEqual(m["metrics"][key].value,D(0))
        onset=i["regime_by_bar"].index("TREND_UP")
        promote=next(x["bar_index"] for x in i["protected_swings"] if x["action"].startswith("PROMOTE:"))
        self.assertGreaterEqual(promote-onset,5)
        cut=rows[:promote]
        w=Window(rows[onset]["open_time_us"],cut[-1]["interval_end_us"],"4h")
        m=single(cut,run(cut,d,w),w)
        self.assertEqual(m["metrics"]["ProtectedTurnover"].support,"VALID")
        self.assertEqual(m["metrics"]["ProtectedTurnover"].value,D(0))
        self.assertEqual(m["metrics"]["MissingProtectedRate"].support,"NA")
        self.assertGreater(m["counts"]["no_promotion_episodes"],0)
    def test_gap_not_bridged(self):
        rows,d=data("4h","S8");w=Window(rows[48]["open_time_us"],rows[-1]["interval_end_us"],"4h")
        m=single(rows,run(rows,d,w),w)
        self.assertEqual(m["counts"]["unobserved_scored_bars"],1)
        self.assertEqual(sum(x["scored_bars"] for x in m["episodes"]),m["counts"]["scored_bars"])
        self.assertGreaterEqual(sum(x["right_censored"] for x in m["episodes"]),2)
        broken=[dict(x,analysis_island_id="ONE") for x in rows]
        with self.assertRaises(MetricError):validate_records(broken,w)
    def test_end_boundary_and_empty(self):
        rows,d=data();w=Window(rows[48]["open_time_us"],rows[-2]["interval_end_us"],"4h")
        with self.assertRaises(MetricError):run(rows,d,w)
        cut=rows[:-1];m=single(cut,run(cut,d,w),w)
        self.assertEqual(m["counts"]["scored_bars"],len(cut)-48)
        m=single([],run([],d,w),w)
        self.assertEqual(m["metrics"]["SwingDensity"].support,"NA")
        self.assertEqual(m["metrics"]["ConfirmationDelayMedian"].support,"NA")
    def test_invalid_run_hash_and_timestamp(self):
        rows,d=data();w=Window(rows[48]["open_time_us"],rows[-1]["interval_end_us"],"4h");r=run(rows,d,w)
        changed=copy.deepcopy(rows);changed[0]["volume"]="2"
        with self.assertRaises(MetricError):single(changed,r,w)
        x=copy.deepcopy(r);x["islands"][0]["swings"][0]["confirmation_end_us"]+=1
        with self.assertRaises(MetricError):single(rows,x,w)
        i=x["islands"][0];i["result_sha256"]=_sha256({k:v for k,v in i.items() if k!="result_sha256"});x["run_sha256"]=_sha256({k:v for k,v in x.items() if k!="run_sha256"})
        with self.assertRaises(MetricError):single(rows,x,w)
    def test_support_exact_and_known_zero(self):
        self.assertEqual(ratio(0,540,1000,540,"TWO_SIDED").support,"VALID")
        self.assertEqual(ratio(0,539,1000,540,"TWO_SIDED").support,"INCONCLUSIVE")
        self.assertEqual(ratio(0,0,1000,540,"TWO_SIDED").value,None)
        self.assertEqual(delay_metrics([1,2,3,4])["ConfirmationDelayP90"].support,"INCONCLUSIVE")
        self.assertEqual(delay_metrics([1,2,3,4,5])["ConfirmationDelayP90"].value,D("4.6"))
    def test_recurrence(self):
        a,b=ASSETS[:2];s="2025H1"
        e=lambda a,m,seg=s:Evidence(a,seg,m,"ROBUST_EXCESS")
        def dec(rows):return recurrence(rows,phase="VAL",timeframe="4h")
        self.assertFalse(dec([e(a,"ConfirmationDelayMedian"),e(a,"ConfirmationDelayP90")])["material_recurrence"])
        self.assertFalse(dec([e(a,"SwingDensity"),e(a,"ConfirmationDelayP90")])["material_recurrence"])
        self.assertFalse(dec([e(a,"SwingDensity"),e(a,"SwingDensity","2025H2")])["material_recurrence"])
        self.assertTrue(dec([e(a,"SwingDensity"),e(b,"SwingDensity")])["material_recurrence"])
        self.assertTrue(dec([e(a,"SwingDensity"),e(a,"EventDensity/RECLAIM")])["material_recurrence"])
        self.assertEqual(dec([e(a,"SwingStability_BASE")])["status"],"INCONCLUSIVE")
        self.assertEqual(dec([Evidence(a,s,"SwingDensity","MARGINAL_FLAG")])["status"],"NO_MATERIAL_RECURRENCE_OBSERVED")
        with self.assertRaises(ValueError):dec([e(a,"SwingDensity"),e(a,"SwingDensity")])


class TestPair(unittest.TestCase):
    def test_identical_pair_with_prefix(self):
        from scored_pair import pair
        rows,d=data("4h","S1",1);w=Window(rows[48]["open_time_us"],rows[-1]["interval_end_us"],"4h")
        r=run(rows,d,w);p=pair(rows,r,r,w)
        self.assertEqual(p["metrics"]["SwingStability_BASE"].value,D(1))
        self.assertEqual(p["metrics"]["SwingStability_BASE"].support,"VALID")
        self.assertEqual(p["metrics"]["EventStability"].value,D(1))
        self.assertEqual(p["metrics"]["FragmentationIndicator"].support,"NA")
    def test_empty_and_small_pairs(self):
        from scored_pair import pair_metric,pair
        self.assertEqual(pair_metric(0,0,0).support,"NA")
        self.assertEqual(pair_metric(4,4,5).support,"INCONCLUSIVE")
        self.assertEqual(pair_metric(0,5,5).support,"VALID")
        rows,d=data();w=Window(rows[-1]["open_time_us"],rows[-1]["interval_end_us"],"4h")
        r=run(rows,d,w);p=pair(rows,r,r,w)
        self.assertEqual(p["metrics"]["SwingStability_BASE"].support,"NA")
    def test_gap_pair_boundary_counts(self):
        from scored_pair import pair
        rows,d=data("4h","S8",1);w=Window(rows[48]["open_time_us"],rows[-1]["interval_end_us"],"4h")
        r=run(rows,d,w);p=pair(rows,r,r,w)
        self.assertEqual(len(p["scopes"]),2)
        self.assertEqual(p["eligible_counts"]["BASE_m"],p["eligible_counts"]["BASE_a"])
        self.assertEqual(sum(x["scored_bars"] for x in p["scopes"]),single(rows,r,w)["counts"]["scored_bars"])

class TestSelection(unittest.TestCase):
    def test_no_compensation_and_components(self):
        from selection_core import Candidate,pareto,components,detector_neighbors
        c=lambda k,v,s="ADMISSIBLE":Candidate(k,tuple(D(x) for x in v),s)
        self.assertEqual(pareto([c("A",(1,3)),c("B",(3,1)),c("C",(4,4)),c("D",(0,0),"INCONCLUSIVE")]),("A","B"))
        self.assertEqual(pareto([c("A",(1,1)),c("B",(1,1))]),("A","B"))
        self.assertEqual(components(["A","B","C","D"],[("A","B"),("B","C")]),(("A","B","C"),("D",)))
        self.assertTrue(detector_neighbors(("ATR",10,1),("ATR",14,1),[("ATR","MEDIAN"),(10,14,21),(1,2)],estimator_axis=0))
        self.assertFalse(detector_neighbors(("ATR",10,1),("ATR",21,1),[("ATR","MEDIAN"),(10,14,21),(1,2)],estimator_axis=0))
        self.assertFalse(detector_neighbors(("ATR",10,1),("MEDIAN",10,1),[("ATR","MEDIAN"),(10,14,21),(1,2)],estimator_axis=0))

if __name__=="__main__":unittest.main()
