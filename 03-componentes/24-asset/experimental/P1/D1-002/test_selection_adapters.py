import unittest
from decimal import Decimal as D
from dataclasses import replace
from selection_adapters import *
from synthetic_gate import read_spec,generate
from test_structural import SPEC
from scored_metrics import replay,single
from scored_pair import pair
from structural_units import candle

class SelectionAdaptersTest(unittest.TestCase):
    def test_detector_isolated_metrics_match_integrated(self):
        spec=read_spec(SPEC)
        for tf in ("4h","1d"):
            for fam in ("S1","S8"):
                f=generate(spec,next(x for x in spec["families"] if x["id"]==fam),spec["variants"][1],tf)
                rows=list(f.candles);w=Window(rows[f.warmup]["open_time_us"],rows[-1]["interval_end_us"],tf)
                ds=list(detectors(tf))[:2];a,b=[detector_cell(rows,w,d) for d in ds]
                cfg={"q":".25","b":"0","m":"2"}
                ra,rb=[replay(rows,w,profile_id=str(j),detector=d,structural=cfg) for j,d in enumerate(ds)]
                for det,r in ((a,ra),(b,rb)):
                    m=single(rows,r,w)
                    for name,v in det["metrics"].items():self.assertEqual(v,m["metrics"][name])
                    for name,v in det["counts"].items():self.assertEqual(v,m["counts"][name])
                edge=detector_edge(rows,w,a,b)
                self.assertEqual(edge["stability"],pair(rows,ra,rb,w)["metrics"]["SwingStability_BASE"])
                with self.assertRaises(ValueError):detector_edge(rows,w,a,b|{"input_sha256":"wrong"})
    def test_support_and_frozen_grid(self):
        data={c:D(1) for c in CELLS[:8]}
        self.assertIsNone(aggregate_metric(data)["value"]) # 2 assets
        data[CELLS[8]]=D(1)
        self.assertEqual(aggregate_metric(data)["value"],D(1))
        for tf in ("4h","1d"):
            self.assertEqual(len(edge_population(tf,"M1",{})["edges"]),5)
            self.assertEqual(len(edge_population(tf,"M3",{})["edges"]),76)
            self.assertEqual(edge_population(tf,"M2",{})["status"],"BASELINE_ONLY")
    def test_plateau_and_missing(self):
        coords=list(registry("4h","M1"))
        edges=edge_population("4h","M1",{})["edges"]
        obs={e:{c:(D(".1"),D(1)) for c in CELLS} for e in edges}
        r=proposed_plateau("4h","M1",coords,obs)
        self.assertEqual(len(r["eligible"]),6)
        self.assertEqual(r["status"],PROPOSAL)
        del obs[next(iter(obs))]
        self.assertTrue(proposed_plateau("4h","M1",coords,obs)["plateau"]["unresolved_edges"])
    def test_structural_grid_noncompensation(self):
        d=next(iter(registry("4h","M1")))
        names=("worst_deadline","verified_defects")
        rows=[StructuralEvidence(d,p,"ADMISSIBLE",(D(j),D(0))) for j,p in enumerate(GRID)]
        r=structural_front("4h","M1",[d],rows,names)
        self.assertEqual(len(r["selected"]),1)
        self.assertEqual(structural_front("4h","M1",[d],rows[:-1],names)["status"],"INCONCLUSIVE")
        rows=[replace(e,objectives=(D(j),D(len(rows)-j))) for j,e in enumerate(rows)]
        self.assertEqual(structural_front("4h","M1",[d],rows,names)["reason"],"PARETO_CAPACITY_EXCEEDED")
        with self.assertRaises(ValueError):structural_front("4h","M1",[d],rows,("density","coverage"))


class StageTest(unittest.TestCase):
    def test_full_detector_grid_and_m2_baseline(self):
        from scored_metrics import ratio
        ds=registry("4h","M2")
        ev={}
        for j,d in enumerate(ds):
            g={"gate":"FAIL" if j==2 else "PASS","worst_deadline":-1,"forbidden":0,"extra":0,"missed":0,"cases":()}
            metrics={"SwingDensity":ratio(j+4,600,1000,540,"TWO_SIDED"),
                     "ConfirmationDelayMedian":ratio(10,5,1,5,"UPPER")}
            ev[d]={"synthetic":g,"integrity":"PASS","cells":{c:metrics for c in CELLS}}
        result=proposed_detector_stage("4h","M2",ev,{})
        self.assertEqual(result["status"],PROPOSAL)
        self.assertEqual(len(result["selected"]),2)
        self.assertEqual(proposed_detector_stage("4h","M2",{}, {})["status"],"INCONCLUSIVE")
        ev[next(iter(ds))]["cells"]={}
        self.assertEqual(proposed_detector_stage("4h","M2",ev,{})["reason"],"UNRESOLVED_DETECTORS")
    def test_fixture_summary_all_detectors(self):
        spec=read_spec(SPEC);n=0;fails=0
        for tf in ("4h","1d"):
            for d in detectors(tf):
                r=detector_fixture_summary(spec,tf,d)
                self.assertEqual(len(r["cases"]),16)
                n+=1;fails+=r["gate"]=="FAIL"
        self.assertEqual((n,fails),(114,2))

class StructuralEdgeTest(unittest.TestCase):
    def test_edge_diagnostics(self):
        spec=read_spec(SPEC);f=generate(spec,spec["families"][0],spec["variants"][1],"1d")
        rows=list(f.candles);w=Window(rows[f.warmup]["open_time_us"],rows[-1]["interval_end_us"],"1d")
        d=next(detectors("1d"))
        a,b=[replay(rows,w,profile_id=str(i),detector=d,structural={"q":".25","b":v,"m":"2"}) for i,v in enumerate(("0",".25"))]
        r=structural_edge(rows,w,a,b)
        self.assertEqual(r["pair_status"],"COMPUTED");self.assertEqual(len(r["coverage"]),2)
        with self.assertRaises(ValueError):structural_edge(rows,w,a,a)

if __name__=="__main__":unittest.main()
