import os,unittest,json,base64
from unittest.mock import patch,Mock
import preflight as f
class TestPreflight(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"GITHUB_SHA":"a"*40,"EXECUTOR_RESULT":"success","EVIDENCE":f.canon(f.bind("123")|{"runner_sha":"a"*40}).hex()}) if "GITHUB_SHA" in os.environ else patch.dict(os.environ,{"GITHUB_SHA":"a"*40,"EXECUTOR_RESULT":"success"})
        self.env.start();self.addCleanup(self.env.stop)
    def test_executor_conditional(self):
        with patch.object(f,"inv",side_effect=[{}, {f.key("123"):len(f.payload("123"))}]),patch.object(f.p,"aws") as aws:
            f.executor("123")
            self.assertEqual(aws.call_count,2)
            self.assertEqual(aws.call_args_list[0].args[1][-2:],["--if-none-match","*"])
            self.assertIn(b"PreconditionFailed",aws.call_args_list[1].kwargs["denial"])
        with patch.object(f,"inv",return_value={f.key("123"):1}),patch.object(f.p,"aws") as aws:
            with self.assertRaises(ValueError):f.executor("123")
            aws.assert_not_called()
    def test_verifier_requires_success_and_counts(self):
        with patch.object(f,"bounded_ro_read") as read,patch.object(f,"inv",return_value={f.key("123"):len(f.payload("123"))}),patch.object(f.p,"pg",side_effect=["0|0|0","0|0|0|0|0"]),patch.object(f,"out") as out:
            f.verifier("123")
            self.assertEqual(read.call_count,2)
            out.assert_called_once_with("evidence",f.canon(f.bind("123")).hex())
        with patch.dict(os.environ,{"EXECUTOR_RESULT":"failure"}),patch.object(f,"bounded_ro_read") as read,patch.object(f,"out") as out:
            with self.assertRaises(ValueError):f.verifier("123")
            self.assertEqual(read.call_count,1);out.assert_not_called()
    def test_evidence_tamper(self):
        good=f.canon(f.bind("123")).hex()
        self.assertEqual(f.checked_evidence("123",good),bytes.fromhex(good))
        with self.assertRaises(ValueError):f.checked_evidence("124",good)
    def test_cas(self):
        with patch.object(f,"receipt",return_value=b"test"),patch.object(f,"anchor_head",side_effect=[f.ANCHOR_BASE,f.ANCHOR_BASE,"b"*40]),patch.object(f,"gh",side_effect=[{"tree":{"sha":"c"*40}},{"sha":"d"*40},{"sha":"e"*40},{"sha":"b"*40},{"object":{"sha":"b"*40}}]) as gh,patch.object(f,"out"):
            f.publish("123")
            self.assertEqual(gh.call_args.args[2],{"sha":"b"*40,"force":False})
        with patch.object(f,"receipt",return_value=b"test"),patch.object(f,"anchor_head",return_value="f"*40),patch.object(f,"gh") as gh:
            with self.assertRaises(ValueError):f.publish("123")
            gh.assert_not_called()
if __name__=="__main__":unittest.main()
