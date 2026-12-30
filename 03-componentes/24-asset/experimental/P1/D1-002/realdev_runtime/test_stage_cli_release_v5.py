import unittest
from unittest.mock import Mock,patch
import stage_cli_release_v5 as v
from production_stages import RunContext
from source_contract import ContractError
from pathlib import Path
class Release5(unittest.TestCase):
    def scope(self,**kw):
        import real_dev_acquirer as a
        from source_contract import EXPERIMENT,ELIGIBILITY_SHA
        s=dict(epoch_id=v.EPOCH,run_id=v.RUN,experiment=EXPERIMENT,mode=a.AUTHORITY_MODE,
               phase="DEV",is_authorization=True,formal_execution_authorized=False,plan_sha=a.PLAN_SHA,
               eligibility_sha=ELIGIBILITY_SHA,code_sha="3"*64,signing_pub=a.PUBLIC_PIN,
               audience="DEV_PREPARATION_ONLY",seed_git_sha="4"*40)|kw
        return s|dict(scope_sha=a.scope_hash(s),seed_head=a.seed_hash(s))
    def test_overlay_binding(self):
        v.assert_overlay()
        self.assertEqual(v.real_dev_contract.__file__,str(v.OVERLAY/"real_dev_contract.py"))
    def test_scope_and_secrets(self):
        ctx=RunContext("1"*40,123,"3"*64)
        for kw in ({"epoch_id":"REAL-DEV-20261230-01"},{"epoch_id":"REAL-DEV-20261230-02"},{"epoch_id":"REAL-DEV-20261230-03"},{"epoch_id":"REAL-DEV-20261230-04"},{"run_id":"870ed81a8b544702ac1b7c6f0a02ed17"},{"run_id":"e08751e0f78949a5a9c7e7d3efca3156"},
                   {"run_id":"97a2008cf03d49cdbc770db0d3c92e0a"},{"run_id":"86673d4196c24033b0dd735263810e26"},
                   *({"seed_git_sha":x} for x in v.PRIOR_SEEDS)):
            with patch.object(v.devcli,"admission",return_value=(self.scope(**kw),None,None,None)),patch.object(v.ports,"bind") as b:
                with self.assertRaises(ContractError):v.run("offline","precheck",{},ctx,request=Mock(),clock=lambda:0,mono=lambda:0,write=Mock(),eligibility=b"",progress=[])
                b.assert_not_called()
        with patch.object(v.devcli,"admission") as ad:
            with self.assertRaises(ContractError):v.run("offline","precheck",{"REALDEV_TEST":"x"},ctx,request=Mock(),clock=lambda:0,mono=lambda:0,write=Mock(),eligibility=b"",progress=[])
            ad.assert_not_called()
    def test_anchor_only(self):
        r=Mock();f=v.anchor_request(r);base=v.ports.ROOT;old=v.life.BRANCH
        f("GET",base+"/git/ref/heads/"+old,None)
        r.assert_called_once_with("GET",base+"/git/ref/heads/"+v.ANCHOR,None)
        p={"sha":"a"*40,"force":False};f("PATCH",base+"/git/refs/heads/"+old,p)
        r.assert_called_with("PATCH",base+"/git/refs/heads/"+v.ANCHOR,p)
        for method,path,body in [("PATCH",base+"/git/refs/heads/"+old,p|{"force":True}),("GET",base+"/git/ref/heads/"+v.ANCHOR,None),("GET",base+"/git/ref/heads/main",None)]:
            with self.assertRaises(ContractError):f(method,path,body)
        self.assertEqual(r.call_count,2)
    def test_bind(self):
        ctx=RunContext("1"*40,123,"3"*64);s=self.scope();p=[];request=Mock()
        def execute(*args,**kw):
            adapter=kw["bind"]("execute")
            self.assertIs(adapter["transport"],p[0]);self.assertEqual(set(adapter),{"api","pg","aws","transport"})
            self.assertIs(adapter["transport"].transport,v.transport.bounded_get_candidate)
        with patch.object(v.devcli,"admission",return_value=(s,None,None,None)),patch.object(v.devcli,"run_stage",side_effect=execute),patch.object(v,"read_seed"):
            v.run("executor","execute",{},ctx,request=request,clock=lambda:0,mono=lambda:0,write=Mock(),eligibility=b"",progress=p)
        request.assert_not_called()
    def test_safe_source_diagnostics(self):
        for message,code in (("CP86 ZIP source drift","SOURCE_DRIFT"),("CP86 checksum source drift","SOURCE_DRIFT"),("CP86 inventory provenance mismatch","SOURCE_PROVENANCE_MISMATCH"),("CP86 source registry hash","SOURCE_REGISTRY_INVALID"),("secret fake body","CONTRACT_OTHER")):
            p=v.SafeProgress(Mock())
            p.last=(3,"ZIP")
            self.assertEqual(v.diagnostic(ContractError(message),[p]),{"code":code,"last_attempted_pair":3,"last_attempted_kind":"ZIP"})
    def test_seed_readback(self):
        s=self.scope()
        d={"kind":"CP88_ADMIN_SEED_READBACK","epoch":s,"run_scope":v.runtime.expected_scope(s),
           "pairs":[{"asset":p["asset"],"month":p["month"]} for p in v.real_dev_contract.source_plan()],
           "counts":{"control_state":0,"control_events":0,"archives":0,"artifacts":0,"manifests":0},"storage_prefix_empty":True}
        self.assertTrue(v.check_seed(s,d))
        for bad in (d|{"epoch":{}},d|{"run_scope":{}},d|{"pairs":d["pairs"][:-1]},d|{"pairs":list(reversed(d["pairs"]))},d|{"counts":d["counts"]|{"control_state":1}},d|{"storage_prefix_empty":False}):
            with self.assertRaises(ContractError):v.check_seed(s,bad)
        ctx=RunContext("1"*40,123,"3"*64)
        with patch.object(v.devcli,"admission",return_value=(s,None,None,None)),patch.object(v,"read_seed",side_effect=ContractError("CP88 seed evidence hash")),patch.object(v.ports,"bind") as b:
            with self.assertRaises(ContractError):v.run("authority","execute",{},ctx,request=Mock(),clock=lambda:0,mono=lambda:0,write=Mock(),eligibility=b"",progress=[])
            b.assert_not_called()
    def test_digest(self):
        f=Path(__file__).with_name("release_workflow_v5.yml")
        if not f.is_file():f=v.ROOT.parents[5]/v.life.WORKFLOW
        self.assertEqual(len(v.code_digest(v.ROOT,f)),64)
if __name__=="__main__":unittest.main()
