import copy,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from admission_cp175 import load,verify_cell,formal_entry,scope_digest,read_pinned,ADJ_PIN
import expanded_executor_cp175 as candidate
import expanded_executor as previous
from expanded_offline_flow import package,MockOutput
import test_cp167
from synthetic_gate import read_spec

class Admission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cells,cls.ctx=load(Path(os.environ["CP173_PACKAGE"]),Path(os.environ["CP174_PACKAGE"]))
        import zipfile
        with zipfile.ZipFile(os.environ["CP174_PACKAGE"]) as z:
            adj=json.loads(z.read("adjudication.json"))
        cls.d={(v["asset"],v["timeframe"],v["segment"]):v for v in adj["cells"]}
    def test_scope(self):
        self.assertEqual(len(self.cells),48);self.assertEqual(sum(len(v["rows"]) for v in self.cells.values()),35322)
        self.assertEqual(self.ctx["input_roster_sha256"],"b7f439429054b20af8638abcb380a986070b658ce32bb85100464c4616c05214")
        self.assertFalse(self.ctx["formal_execution_authorized"])
    def test_real_not_synthetic(self):
        k=next(iter(self.cells))
        with self.assertRaises(ValueError):candidate.verify_cell(k,self.cells[k])
        with self.assertRaises(RuntimeError):formal_entry()
        with self.assertRaises(RuntimeError):candidate.live_entry()
    def test_tampered_rows(self):
        k=next(iter(self.cells));s=copy.deepcopy(self.cells[k]);d=self.d[k]
        s["rows"][0]["close"]="1.2345";s["sha256"]=scope_digest(k,s["rows"])
        with self.assertRaises(ValueError):verify_cell(k,s,d)
    def test_bridged_or_wrong_identity(self):
        k=next(iter(self.cells));s=copy.deepcopy(self.cells[k]);d=self.d[k];s["rows"][-1]["analysis_island_id"]=s["rows"][0]["analysis_island_id"];s["sha256"]=scope_digest(k,s["rows"])
        with self.assertRaises(ValueError):verify_cell(k,s,d)
        with self.assertRaises(ValueError):verify_cell((k[0],k[1],"VAL"),self.cells[k],d)
    def test_wrong_artifact(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"artifact";p.write_bytes(b"unapproved")
            with self.assertRaises(ValueError):read_pinned(p,ADJ_PIN)
    def test_wrong_coverage(self):
        k=next(iter(self.cells));s=copy.deepcopy(self.cells[k]);s["coverage"]["score_kept"]+=1
        with self.assertRaises(ValueError):verify_cell(k,s,self.d[k])

class Synthetic(unittest.TestCase):
    def test_structural_candidate(self):
        # Existing structural-grid fixture, with candidate verification injection.
        with patch.object(test_cp167,"measure_structure",candidate.measure_structure):
            test_cp167.Diagnostics("test_structural_evidence").test_structural_evidence()
    def test_one_shot_candidate(self):
        # Reuse CP167 fixtures/receipt/readback; only synthetic rows enter selection.
        import expanded_offline_flow
        test_cp167.MockFlow.setUpClass()
        instance=test_cp167.MockFlow("test_03_full_one_shot_flow")
        with patch.object(expanded_offline_flow,"result",candidate.result):
            instance.test_03_full_one_shot_flow()

if __name__=="__main__":unittest.main()
