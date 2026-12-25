import unittest
from offline_pipeline import *
from scored_metrics import ratio
from synthetic_gate import read_spec
from test_structural import SPEC

class PipelineTest(unittest.TestCase):
    def fabricated(self):
        ds=registry("4h","M2")
        ev={}
        for j,d in enumerate(ds):
            g={"gate":"PASS" if j==0 else "FAIL","worst_deadline":-1,"forbidden":0,"extra":0,"missed":0,"cases":()}
            m={"SwingDensity":ratio(10,600,1000,540,"TWO_SIDED"),"ConfirmationDelayMedian":ratio(10,5,1,5,"UPPER")}
            ev[d]={"synthetic":g,"integrity":"PASS","cells":{c:m for c in CELLS}}
        return ev
    def provider(self,retained):
        from selection_adapters import Observation
        self.assertEqual(len(retained),1);d=retained[0];o=Observation(D(0),"VALID")
        rows=[StructuralAssessment(d,p,"ADMISSIBLE",D(j),0) for j,p in enumerate(GRID)]
        edges={(d,a,b):{c:(o,o,o) for c in CELLS} for a,b in structural_neighbors()}
        return rows,edges
    def test_both_stages_and_hold(self):
        r=compose_group("4h","M2",self.fabricated(),{},self.provider)
        self.assertEqual(r["status"],"DIAGNOSTIC_PROPOSAL");self.assertEqual(len(r["candidates"]),1)
        def forbidden(_):self.fail("structural provider called before detector stage")
        r=compose_group("4h","M2",{}, {},forbidden)
        self.assertEqual(r["status"],"INCONCLUSIVE")
        self.assertEqual(compose_all({})["reason"],"INCOMPLETE_METHOD_TIMEFRAME_GRID")
        groups={(tf,m):{"scope":"OFFLINE_REHEARSAL","timeframe":tf,"method":m,"candidates":(),"status":"NO_ADMISSIBLE_PROFILE"} for tf,m in GROUPS}
        self.assertEqual(compose_all(groups)["status"],"NO_ADMISSIBLE_PROFILE")
        groups["4h","M2"]=compose_group("4h","M2",self.fabricated(),{},self.provider)
        self.assertEqual(len(compose_all(groups)["candidates"]),1)
        groups["4h","M1"]["status"]="INCONCLUSIVE"
        self.assertFalse(compose_all(groups)["candidates"])
    def test_measured_detector_and_source_gate(self):
        spec=read_spec(SPEC);cells=fixture_cells(spec,"1d")
        e,edges=measured_detector_evidence(spec,"1d","M2",cells)
        self.assertEqual(len(e),3);self.assertFalse(edges)
        self.assertTrue(all(len(v["cells"])==16 for v in e.values()))
        c=CELLS[0];cells[c]["rows"][0]["instrument"]="BTCUSDT"
        with self.assertRaises(ValueError):measured_detector_evidence(spec,"1d","M2",cells)
    def test_dev_only_reference_and_validation_recurrence(self):
        from recurrence import SEGMENTS
        from robust_reference import ASSETS
        m={"SwingDensity":ratio(50,1000,1000,540,"TWO_SIDED")}
        f=dev_references({c:m for c in CELLS})
        high={"SwingDensity":ratio(100,1000,1000,540,"TWO_SIDED")}
        rows={c:(high if c[0] in ASSETS[:2] else m) for c in product(ASSETS,SEGMENTS["VAL"])}
        r=compare_validation("VAL","4h",f,rows)
        self.assertTrue(r["recurrence"]["material_recurrence"])
        with self.assertRaises(ValueError):dev_references(rows)
        self.assertEqual(f,dev_references({c:m for c in CELLS}))

if __name__=="__main__":unittest.main()
