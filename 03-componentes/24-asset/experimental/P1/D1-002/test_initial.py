import unittest
from pathlib import Path
from decimal import Decimal as D
from itertools import product
from synthetic_gate import *
from robust_reference import Cell, ASSETS, DEV_SEGMENTS, reference, excess

SPEC=Path(__file__).parent.parent/"P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json"
if not SPEC.is_file(): SPEC=SPEC.parent/"spec"/SPEC.name
class TestInitial(unittest.TestCase):
    def test_geometry(self):
        spec=read_spec(SPEC)
        checks={x["id"]:x for x in spec["generator"]["static_geometry_checks"]}
        for f,v,tf in product(spec["families"],spec["variants"],TF_US):
            x=generate(spec,f,v,tf)
            self.assertEqual(len(x.candles),checks[x.name]["bars"])
            self.assertEqual(len(x.targets),checks[x.name]["anchors"] if x.mode=="CLEAR" else 0)
            if x.mode=="GAP": self.assertEqual(len(split_analysis_islands(x.candles)),2)
    def test_registry(self):
        for tf in TF_US:
            ds=list(detectors(tf))
            self.assertEqual(Counter(d["method"] for d in ds),{"M1":6,"M2":3,"M3":48})
            self.assertEqual(len({json.dumps(d,sort_keys=True) for d in ds}),57)
    def test_match_deadline_and_uniqueness(self):
        spec=read_spec(SPEC)
        f=generate(spec,spec["families"][0],spec["variants"][0],"4h")
        from d1_swings import Swing
        a=f.targets[0]
        def swing(conf):
            return Swing(a[0],a[1],0,str(a[2]),conf,0,"M1","SYNTH")
        self.assertEqual(match_targets(f,[swing(a[3]+1)]),())
        self.assertEqual(len(match_targets(f,[swing(a[3]),swing(a[3])])),1)
    def test_fence_boundary_and_na(self):
        cells=[Cell(a,s,D("10"),"VALID") for a,s in product(ASSETS,DEV_SEGMENTS)]
        r=reference(cells,direction="UPPER")
        self.assertEqual(r["status"],"VALID")
        self.assertEqual(r["outer"]["upper"],D("10"))
        self.assertEqual(excess(D("10"),D("1"),r,support="VALID"),"WITHIN_REFERENCE")
        self.assertEqual(excess(D("11"),D("1"),r,support="VALID"),"MARGINAL_FLAG")
        self.assertEqual(excess(D("11.01"),D("1"),r,support="VALID"),"ROBUST_EXCESS")
        self.assertEqual(excess(None,None,r,support="NA"),"NA")
    def test_reference_insufficient(self):
        cells=[Cell(a,s,D("1"),"VALID") for a,s in product(ASSETS[:2],DEV_SEGMENTS)]
        self.assertEqual(reference(cells,direction="TWO_SIDED")["status"],"LIMITED_REFERENCE")
        with self.assertRaises(ValueError): reference(cells+cells[:1],direction="UPPER")
    def test_loo_sensitivity(self):
        cells=[Cell(a,s,D(str(i*10+j)),"VALID") for i,a in enumerate(ASSETS) for j,s in enumerate(DEV_SEGMENTS)]
        r=reference(cells,direction="TWO_SIDED")
        self.assertLessEqual(r["outer"]["lower"],r["full"]["lower"])
        self.assertGreaterEqual(r["outer"]["upper"],r["full"]["upper"])
        self.assertEqual(len(r["folds"]),4)
if __name__=="__main__": unittest.main()
