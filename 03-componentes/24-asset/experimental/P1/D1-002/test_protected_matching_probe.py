import unittest
from itertools import product
from collections import namedtuple
from d1_matching import match_protected_promotions
from iterative_matching import match_swings
from protected_matching_probe import monotonic_protected
from d1_structure import ProtectedSwingSnapshot
from d1_swings import Swing
from structural_units import candle
from synthetic_gate import read_spec,generate,detectors,TF_US
from structural_integration import run
from d1_runner import split_analysis_islands
from test_structural import SPEC

def p(j,t,e,kind="LOW"):
    return ProtectedSwingSnapshot(str(j),t,t,"PROMOTE:UNIT",kind,e,"99","0")

class ProtectedMatchingTests(unittest.TestCase):
    def test_crossing_counterexample(self):
        rows=[candle("4h",i,100,101,99,100) for i in range(30)]
        swing=Swing("LOW",14,rows[14]["open_time_us"],"99",15,rows[15]["interval_end_us"],"UNIT","UNIT")
        m=match_swings([swing],[swing],rows,timeframe="4h")
        a=[p(0,20,14),p(1,21,14)];b=[p(0,18,14),p(1,20,14)]
        old=match_protected_promotions(a,b,m,timeframe="4h")
        new=monotonic_protected(a,b,m,timeframe="4h")
        self.assertEqual([(x.a_index,x.b_index) for x in old.matched_pairs],[(0,1),(1,0)])
        self.assertEqual([(x.a_index,x.b_index) for x in new.matched_pairs],[(0,0),(1,1)])
        self.assertEqual(new.match_count,2)
    def test_fixture_comparison(self):
        spec=read_spec(SPEC);comparisons=0
        for tf in TF_US:
            ds={}
            for d in detectors(tf):ds.setdefault(d["method"],[]).append(d)
            for method,fam,var in product(ds,spec["families"],spec["variants"]):
                f=generate(spec,fam,var,tf);a,b=[run(f.candles,d,".25","0",2) for d in ds[method][:2]]
                for (_,bars),ia,ib in zip(split_analysis_islands(f.candles),a["islands"],b["islands"]):
                    sa,sb=([Swing(**s) for s in i["swings"]] for i in (ia,ib))
                    pa,pb=([ProtectedSwingSnapshot(**s) for s in i["protected_swings"]] for i in (ia,ib))
                    m=match_swings(sa,sb,bars,timeframe=tf)
                    self.assertEqual(monotonic_protected(pa,pb,m,timeframe=tf),match_protected_promotions(pa,pb,m,timeframe=tf));comparisons+=1
        self.assertEqual(comparisons,108)
    def test_empty_and_stress(self):
        from types import SimpleNamespace
        n=700
        m=SimpleNamespace(eligible_extrema_a=tuple(range(n)),eligible_extrema_b=tuple(range(n)),matched_pairs=[SimpleNamespace(a_extremum_index=i,b_extremum_index=i) for i in range(n)])
        a=[p(i,i+15,i) for i in range(n)]
        self.assertIsNone(monotonic_protected([],[],m,timeframe="4h").protected_stability)
        r=monotonic_protected(a,a,m,timeframe="4h");self.assertEqual(r.match_count,n);self.assertEqual(r.protected_stability,"1")

if __name__=="__main__":unittest.main()
