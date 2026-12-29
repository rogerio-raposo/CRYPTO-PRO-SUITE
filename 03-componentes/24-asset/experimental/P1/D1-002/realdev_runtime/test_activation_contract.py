import unittest
from dataclasses import replace
from source_contract import canonical,sha,ContractError
import activation_contract as ac
from test_production_stages import StageTest

class ActivationTest(unittest.TestCase):
    def setUp(self):
        t=StageTest(next(n for n in dir(StageTest) if n.startswith("test_")))
        StageTest.setUpClass();t.setUp();self.addCleanup(t.doCleanups)
        self.scope=t.s;self.ctx=t.ctx;self.records={};self.now=1000
        common=ac.bound(self.scope,self.ctx)
        self.ad=common|dict(kind="OWNER_APPROVAL_RECORDED",decision="APPROVE_REAL_DEV_PREPARATION",formal_execution_authorized=False,
          stages=list(ac.STAGES),plan_sha=self.scope["plan_sha"],eligibility_sha=self.scope["eligibility_sha"],
          decision_reference="synthetic-test-only",issued_at=900,expires_at=4600)
        self.ap=self.put("approval",self.ad)
        self.rd=common|dict(kind="RUN_BINDING",approval_commit=self.ap.commit,approval_sha=self.ap.digest,
         seed_git_sha=self.scope["seed_git_sha"],github_run_id=self.ctx.github_run_id,github_run_attempt=1,formal_execution_authorized=False)
        self.rp=self.put("activation",self.rd)
        self.bd=common|dict(kind="FREE_BUDGET_OBSERVATION",github_run_id=self.ctx.github_run_id,seed_git_sha=self.scope["seed_git_sha"],
         control_project="polished-cherry-87414922",dev_project="mute-paper-13705620",source="AUTHENTICATED_CONSOLE_OBSERVATION",
         github_actions_limit_cents=0,github_actions_spent_cents=0,github_actions_paid_usage_blocked=True,observed_at=990,
         plan="free",egress_available=5_000_000_000,object_storage_available=5_000_000_000)
        self.bp=self.put("budget",self.bd)
    def put(self,kind,d):
        raw=canonical(d);p=ac.Pin(str(len(self.records)+1)*40,sha(raw));self.records[p.commit,ac.PATHS[kind]]=raw;return p
    def read(self,c,p):return self.records[c,p]
    def gate(self,ap=None,rp=None):return ac.gate_reader(self.read,ap or self.ap,rp or self.rp,lambda:self.now)
    def budget(self,bp=None):return ac.budget_reader(self.read,bp or self.bp,self.gate(),lambda:self.now)(self.scope,self.ctx)
    def test_positive(self):
        for stage in ac.STAGES:self.assertEqual(self.gate()(stage,self.scope,self.ctx)["approval_evidence_sha"],self.rp.digest)
        self.assertTrue(self.budget()["paid_spend_blocked"])
    def test_altered_bytes(self):
        self.records[self.ap.commit,ac.PATHS["approval"]]+=b" "
        with self.assertRaises(ContractError):self.gate()("issue",self.scope,self.ctx)
    def test_invalid_decision(self):
        p=self.put("approval",self.ad|{"decision":"PREP_ONLY"})
        with self.assertRaises(ContractError):self.gate(ap=p)("issue",self.scope,self.ctx)
    def test_run_binding(self):
        p=self.put("activation",self.rd|{"github_run_attempt":2})
        with self.assertRaises(ContractError):self.gate(rp=p)("issue",self.scope,self.ctx)
    def test_expired(self):
        self.now=4600
        with self.assertRaises(ContractError):self.gate()("issue",self.scope,self.ctx)
    def test_invalid_budget(self):
        for field,val in [("plan","paid"),("egress_available",1),("object_storage_available",1),
          ("github_actions_paid_usage_blocked",False),("observed_at",1),("observed_at",1001)]:
            with self.subTest(field=field,val=val),self.assertRaises(ContractError):
                self.budget(self.put("budget",self.bd|{field:val}))
    def test_missing_pin(self):
        with self.assertRaises(ContractError):ac.read_record(self.read,None,"approval")
    def test_github_exact_reader(self):
        import base64
        raw=canonical(self.ad)
        def req(method,path,body):
            self.assertEqual(method,"GET");self.assertIsNone(body)
            self.assertTrue(path.endswith(ac.PATHS["approval"]+"?ref="+self.ap.commit))
            return dict(type="file",path=ac.PATHS["approval"],encoding="base64",size=len(raw),content=base64.b64encode(raw).decode())
        r=ac.github_record_reader(req)
        self.assertEqual(ac.read_record(r,self.ap,"approval"),self.ad)
        with self.assertRaises(ContractError):r(self.ap.commit,"other")
