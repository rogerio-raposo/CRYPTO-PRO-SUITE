import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import stage_cli_release_v2 as v
import retry_candidate_v2 as r
from test_retry_candidate_v2 import RetryTest
from production_stages import RunContext
from source_contract import ContractError

class ReleaseV2Test(unittest.TestCase):
    def test_precheck_rejects_old_scope_and_secrets_before_bind(self):
        ctx=RunContext("1"*40,123,"3"*64);s=RetryTest().scope(run_id=r.OLD_RUN)
        with patch.object(v.devcli,"admission",return_value=(s,None,None,None)) as a,patch.object(v.retry,"candidate_bind") as b:
            with self.assertRaises(ContractError):v.run("offline","precheck",{},ctx,request=Mock(),clock=lambda:0,mono=lambda:0,write=Mock(),eligibility=b"",progress=[])
            with self.assertRaises(ContractError):v.run("offline","precheck",{"REALDEV_TEST":"x"},ctx,request=Mock(),clock=lambda:0,mono=lambda:0,write=Mock(),eligibility=b"",progress=[])
            self.assertEqual(a.call_count,1);b.assert_not_called()
    def test_bound_transport_and_safe_diagnostic(self):
        ctx=RunContext("1"*40,123,"3"*64);s=RetryTest().scope();p=[];request=Mock()
        def execute(*args,**kw):
            adapter=kw["bind"]("execute")
            self.assertIs(adapter["transport"],p[0])
            self.assertEqual(set(adapter),{"api","pg","aws","transport"})
        with patch.object(v.devcli,"admission",return_value=(s,None,None,None)),patch.object(v.devcli,"run_stage",side_effect=execute):
            v.run("executor","execute",{},ctx,request=request,clock=lambda:0,mono=lambda:0,write=Mock(),eligibility=b"",progress=p)
        request.assert_not_called()
        self.assertEqual(v.diagnostic(ContractError("arbitrary secret"),p),{"code":"CONTRACT_OTHER","last_attempted_pair":0,"last_attempted_kind":"NONE"})
    def test_digest_binds_workflow(self):
        f=Path(__file__).with_name("release_workflow_v2.yml")
        if not f.is_file():f=v.ROOT.parents[5]/v.life.WORKFLOW
        self.assertEqual(len(v.code_digest(v.ROOT,f)),64)
if __name__=="__main__":unittest.main()
