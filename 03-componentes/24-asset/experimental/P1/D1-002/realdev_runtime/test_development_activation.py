import unittest,copy
from unittest.mock import Mock
import development_activation as dev
import activation_contract as ac
import production_stages as ps
import lifecycle_candidate as life
from test_production_stages import StageTest
from source_contract import canonical,sha,ContractError

class DevelopmentActivationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):StageTest.setUpClass()
    def setUp(self):
        self.t=StageTest("test_full_stage_pipeline");self.t.setUp();self.addCleanup(self.t.doCleanups)
        self.ctx=self.t.ctx
        self.run=self.t.t.run|{"actor":{"login":dev.OWNER}}
        self.now=1000
        self.doc=dict(kind="OWNER_APPROVAL_RECORDED",decision="APPROVE_REAL_DEV_PREPARATION",
             decision_reference="artificial fixture; not owner authorization",scope=self.t.s,
             runner_sha=self.ctx.runner_sha,code_sha=self.ctx.code_sha,stages=list(ac.STAGES),
             issued_at=999,expires_at=4600,formal_execution_authorized=False,
             budget=dict(kind="FREE_BUDGET_OBSERVATION",source="AUTHENTICATED_CONSOLE_OBSERVATION",
              control_project="polished-cherry-87414922",dev_project="mute-paper-13705620",
              github_actions_limit_cents=0,github_actions_spent_cents=0,github_actions_paid_usage_blocked=True,
              observed_at=999,plan="free",egress_available=5_000_000_000,object_storage_available=5_000_000_000))
    def activate(self,doc=None,run=None,ctx=None,pin=None,raw=None):
        doc=self.doc if doc is None else doc;run=self.run if run is None else run
        raw=canonical(doc) if raw is None else raw
        pin=ac.Pin("1"*40,sha(raw)) if pin is None else pin
        def reader(commit,path):
            self.assertEqual(commit,pin.commit);self.assertEqual(path,dev.PATH)
            return raw
        return dev.activate(reader,pin,ctx or self.ctx,lambda:self.now,lambda _:run)
    def test_one_record_full_pipeline_mock_ports(self):
        s,gate,budget=self.activate()
        self.assertEqual(s,self.t.s)
        self.assertEqual(len(ps.admin_seed_text(s,self.ctx,self.t.api,gate=gate)),2)
        self.assertEqual(self.t.pg_calls,[])
        self.t.g=ps.issue_stage(s,self.ctx,self.t.api,self.t.pg,self.t.sign,gate=gate,now=1000,expires=4400)
        e=self.t.execute(gate=gate,budget_reader=budget)
        v=ps.verify_stage(s,self.t.g,self.ctx,self.t.api,self.t.pg,self.t.aws,self.t.p.elig,e,gate=gate,wall=self.t.clock)
        receipt,att=ps.sign_stage(s,self.t.g,self.ctx,self.t.api,v,sha(canonical(v)),self.t.sign,self.t.run_metadata,gate=gate,now=1000)
        commit=ps.publish_stage(s,self.t.g,self.ctx,self.t.api,receipt,att,self.t.run_metadata,gate=gate,now=1000)
        result=ps.finish_stage(s,self.t.g,self.ctx,self.t.api,self.t.pg,receipt,att,commit,self.t.run_metadata,gate=gate,now=1000)
        self.assertEqual(result,sha(canonical(receipt)));self.assertEqual(len(self.t.objects),329)
    def test_invalid_record(self):
        for patch in ({"decision":"DENY"},{"formal_execution_authorized":True},{"runner_sha":"0"*40},{"code_sha":"0"*64},
             {"expires_at":1000},{"decision_reference":""},{"stages":["issue"]},{"scope":self.t.s|{"phase":"HOLDOUT"}},
             {"scope":self.t.s|{"phase":"VAL"}},{"scope":self.t.s|{"seed_git_sha":"0"*40}}):
            with self.subTest(patch=patch),self.assertRaises(ContractError):self.activate(self.doc|patch)
        with self.assertRaises(ContractError):self.activate(pin=ac.Pin("1"*40,"0"*64))
        with self.assertRaises(ContractError):self.activate(raw=canonical(self.doc)+b" ")
        with self.assertRaises(ContractError):dev.activate(lambda *_:b"",None,self.ctx,lambda:1000,lambda _:self.run)
        self.assertEqual(self.t.pg_calls,[])
    def test_run_identity_stage_and_mutation(self):
        for patch in ({"actor":{"login":"other"}},{"id":self.ctx.github_run_id+1},{"run_attempt":2},
                      {"event":"push"},{"head_sha":"0"*40},{"head_branch":"main"}):
            with self.subTest(patch=patch),self.assertRaises(ContractError):self.activate(run=self.run|patch)
        s,gate,budget=self.activate()
        with self.assertRaises(ContractError):gate("unauthorized",s,self.ctx)
        with self.assertRaises(ContractError):gate("issue",s|{"phase":"VAL"},self.ctx)
        with self.assertRaises(ContractError):gate("issue",s,ps.RunContext(self.ctx.runner_sha,self.ctx.github_run_id+1,self.ctx.code_sha))
        self.now=4600
        with self.assertRaises(ContractError):gate("issue",s,self.ctx)
        self.assertEqual(self.t.pg_calls,[])
    def test_budget(self):
        for patch in ({"observed_at":0},{"observed_at":1001},{"plan":"paid"},{"github_actions_paid_usage_blocked":False},
             {"github_actions_spent_cents":1},{"egress_available":0},{"object_storage_available":0}):
            s,_,budget=self.activate(self.doc|{"budget":self.doc["budget"]|patch})
            with self.subTest(patch=patch),self.assertRaises(ContractError):budget(s,self.ctx)
        self.assertEqual(self.t.pg_calls,[])
    def test_dispatches_same_logical_scope_not_new_grant(self):
        # Simulated durable state, not a PostgreSQL concurrency claim.
        s,gate,_=self.activate()
        ctx2=ps.RunContext(self.ctx.runner_sha,self.ctx.github_run_id+1,self.ctx.code_sha)
        s2,gate2,_=self.activate(ctx=ctx2,run=self.run|{"id":ctx2.github_run_id})
        self.assertEqual(s,s2)
        self.assertEqual(gate("issue",s,self.ctx)["approval_evidence_sha"],gate2("issue",s2,ctx2)["approval_evidence_sha"])
        issued=set()
        def once(role,q):
            self.assertEqual(role,"authority");self.assertIn(s["run_id"],q)
            if s["run_id"] in issued:raise ContractError("already issued")
            issued.add(s["run_id"]);return "ISSUED"
        ps.issue_stage(s,self.ctx,self.t.api,once,self.t.sign,gate=gate,now=1000,expires=4400)
        with self.assertRaises(ContractError):
            ps.issue_stage(s2,ctx2,self.t.api,once,self.t.sign,gate=gate2,now=1000,expires=4400)
        self.assertEqual(len(issued),1)
        with self.assertRaises(ContractError):dev.live_entry()
