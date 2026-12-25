import unittest
from decimal import Decimal as D
from synthetic_evidence import *
from test_structural import SPEC
from selection_core import detector_plateau,DensityCandidate,density_representatives
from dataclasses import replace

class EvidenceTest(unittest.TestCase):
    def test_independent_geometry_and_clocks(self):
        spec=read_spec(SPEC)
        for g,v in product(spec["families"],spec["variants"]):
            f=generate(spec,g,v,"4h")
            for t in f.targets:
                e=evidence_index(f,t)
                self.assertTrue(t[1]<e<=t[3])
                self.assertLess(abs(D(f.candles[e-1]["close"])-D(f.candles[t[1]]["close"])),D(f.wick)/100)
            for m in M:
                schedule=regime_schedule(f,g,m)
                self.assertEqual(len(schedule),2 if g["id"]=="S5" else int(f.mode=="CLEAR"))
                for r in schedule:self.assertTrue(r["later_anchor"]<r["evidence"]<=r["stage_end"])
                self.assertTrue(all(x["status"]=="CENSORED_NO_LABEL_BY_DEADLINE" for x in regime_clock(f,g,m,["INDETERMINATE"]*len(f.candles))))
    def test_no_forced_match(self):
        spec=read_spec(SPEC);f=generate(spec,spec["families"][0],spec["variants"][0],"1d")
        r=swing_clock(f,[])
        self.assertEqual(r["terminal_anchor"],"CENSORED")
        self.assertTrue(all(x["status"]=="UNMATCHED" and x["evidence_delay"] is None for x in r["targets"]))

class SelectionTest(unittest.TestCase):
    def test_plateau_and_missing_edges(self):
        grid={str(i):(i,) for i in range(6)}
        edges={(str(i),str(i+1)):[(D(".1"),D(1))] for i in range(5)}
        r=detector_plateau(grid,[list(range(6))],set(grid),edges)
        self.assertEqual(r["eligible"],tuple(grid))
        r=detector_plateau(grid,[list(range(6))],set(grid)-{"2"},edges)
        self.assertEqual(r["groups"],(("3","4","5"),))
        del edges[("3","4")]
        r=detector_plateau(grid,[list(range(6))],set(grid),edges)
        self.assertIn(("3","4"),r["unresolved_edges"])
        with self.assertRaises(ValueError):detector_plateau(grid,[list(range(6))],set(grid),{("0","2"):[]})
    def test_density_tie(self):
        c=DensityCandidate("a",D(1),D(-2),0,D(".1"),D(3),("complete",))
        x=replace(c,id="b")
        self.assertEqual(density_representatives([x,c])["selected"],("a",))
        self.assertEqual(density_representatives([x,replace(c,equivalence=("different",))])["status"],"INCONCLUSIVE")
        self.assertEqual(density_representatives([x,replace(c,worst_deadline=D(-3))])["selected"],("a",))
        self.assertEqual(density_representatives([replace(c,id=str(i),density=D(i)) for i in range(4)])["reason"],"AMBIGUOUS_MEDIAN_STRATUM")
