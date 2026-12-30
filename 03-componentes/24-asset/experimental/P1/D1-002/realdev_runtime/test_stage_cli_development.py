import base64,unittest
from unittest.mock import Mock
from pathlib import Path
import stage_cli_development as cli
import stage_cli as common
import development_activation as dev
import production_stages as ps
import production_ports as ports
from test_development_activation import DevelopmentActivationTest as Fixture
from source_contract import canonical,sha,ContractError

class DevelopmentCliTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):Fixture.setUpClass()
    def setUp(self):
        self.f=Fixture("test_one_record_full_pipeline_mock_ports");self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.t=self.f.t;self.ctx=self.f.ctx;self.doc=self.f.doc;self.run=self.f.run
        self.values={};self.requests=[];self.bound=[]
    def request(self,method,path,body):
        self.requests.append((method,path,body))
        self.assertEqual(method,"GET");self.assertIsNone(body)
        if path==ports.ROOT+"/actions/runs/"+str(self.ctx.github_run_id):
            return self.run
        self.assertEqual(path,ports.ROOT+"/contents/"+dev.PATH+"?ref="+"1"*40)
        raw=canonical(self.doc)
        return dict(type="file",path=dev.PATH,encoding="base64",size=len(raw),content=base64.b64encode(raw).decode())
    def bind(self,stage):
        self.bound.append(stage);t=self.t
        return dict(api=t.api,pg=t.pg,aws=t.aws,transport=t.transport,signer=t.sign,run_metadata=t.run_metadata)
    def env(self,stage,*,secrets=True):
        return self.values|dict(APPROVAL_COMMIT="1"*40,APPROVAL_SHA=sha(canonical(self.doc)))|({k:"fixture" for k in common.SECRETS[stage]} if secrets else {})
    def job(self,stage,extra=None):
        cli.precheck(stage,self.env(stage,secrets=False),self.ctx,request=self.request,clock=self.t.clock)
        cli.run_stage(stage,self.env(stage)|(extra or {}),self.ctx,request=self.request,bind=self.bind,
            write=lambda k,v:self.values.update({k.upper():v}),clock=self.t.clock,mono=self.t.mono,eligibility=self.t.p.elig)
    def test_seven_stages_exact_fixed_get(self):
        self.job("offline");self.assertFalse(self.t.pg_calls)
        self.job("authority");self.t.g=common.unpack(self.values,"GRANT")
        for stage in common.JOBS[2:]:self.job(stage)
        self.assertEqual(len(self.t.objects),329)
        self.assertEqual(common.unpack(self.values,"COMPLETION")["receipt_sha"],sha(canonical(common.unpack(self.values,"TERMINAL")["receipt"])))
        self.assertEqual(self.bound,["admin_seed","issue","execute","verify","sign","publish","finish"])
    def test_denial_before_binding(self):
        for patch in ({"APPROVAL_COMMIT":""},{"APPROVAL_SHA":"0"*64}):
            with self.assertRaises((ContractError,TypeError)):self.job("authority",patch)
        self.run=self.run|{"actor":{"login":"unapproved"}}
        with self.assertRaises(ContractError):self.job("authority")
        self.assertFalse(self.bound);self.assertFalse(self.t.pg_calls)
    def test_missing_record_and_secret_precheck(self):
        with self.assertRaises(ContractError):cli.precheck("authority",self.env("authority"),self.ctx,request=self.request,clock=self.t.clock)
        with self.assertRaises(ContractError):cli.precheck("offline",self.env("offline"),self.ctx,request=lambda *_:{},clock=self.t.clock)
        self.assertFalse(self.requests);self.assertFalse(self.bound)
    def test_grant_limited_by_approval(self):
        self.doc=self.doc|{"expires_at":3000}
        self.job("authority")
        self.assertEqual(common.unpack(self.values,"GRANT")["body"]["expires"],3000)
    def test_grant_short_window_rejected(self):
        self.doc=self.doc|{"expires_at":2000}
        with self.assertRaises(ContractError):self.job("authority")
        self.assertFalse(self.bound);self.assertFalse(self.t.pg_calls)
    def test_early_budget_failure(self):
        self.doc=self.doc|{"budget":self.doc["budget"]|{"observed_at":0}}
        with self.assertRaises(ContractError):self.job("executor")
        self.assertFalse(self.bound);self.assertFalse(self.t.pg_calls)
    def test_inert_and_digest(self):
        with self.assertRaises(ContractError):cli.main("offline","precheck")
        with self.assertRaises(ContractError):cli.main("executor","execute")
        self.assertEqual(len(cli.code_digest()),64)
        self.assertNotEqual(cli.code_digest(),cli.bridge.code_digest())

if __name__=="__main__":unittest.main()
