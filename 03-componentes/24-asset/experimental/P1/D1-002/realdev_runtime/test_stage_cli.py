import unittest,copy,os
from unittest.mock import Mock,patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
import stage_cli as cli
import deployment_contract as dc
import activation_contract as ac
from test_production_stages import StageTest
from source_contract import canonical,sha,ContractError
import real_dev_acquirer as a

class CliTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):StageTest.setUpClass()
    def setUp(self):
        self.t=StageTest("test_full_stage_pipeline");self.t.setUp();self.addCleanup(self.t.doCleanups)
        self.ctx=self.t.ctx;self.scope=self.t.s;self.records={}
        self.k=Ed25519PrivateKey.generate();self.pub=self.k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
        common=ac.bound(self.scope,self.ctx)
        self.ap=self.put("approval",common|dict(kind="OWNER_APPROVAL_RECORDED",decision="APPROVE_REAL_DEV_PREPARATION",
          formal_execution_authorized=False,stages=list(ac.STAGES),plan_sha=self.scope["plan_sha"],eligibility_sha=self.scope["eligibility_sha"],
          decision_reference="artificial fixture only",issued_at=999,expires_at=4600))
        self.rp=self.put("activation",common|dict(kind="RUN_BINDING",approval_commit=self.ap["commit"],approval_sha=self.ap["digest"],
          seed_git_sha=self.scope["seed_git_sha"],github_run_id=self.ctx.github_run_id,github_run_attempt=1,formal_execution_authorized=False))
        self.bp=self.put("budget",common|dict(kind="FREE_BUDGET_OBSERVATION",github_run_id=self.ctx.github_run_id,seed_git_sha=self.scope["seed_git_sha"],
          control_project="polished-cherry-87414922",dev_project="mute-paper-13705620",source="AUTHENTICATED_CONSOLE_OBSERVATION",
          github_actions_limit_cents=0,github_actions_spent_cents=0,github_actions_paid_usage_blocked=True,observed_at=999,
          plan="free",egress_available=5_000_000_000,object_storage_available=5_000_000_000))
        self.body=dict(kind="REAL_DEV_RUN_CAPSULE",scope=self.scope,runner_sha=self.ctx.runner_sha,code_sha=self.ctx.code_sha,
          github_run_id=self.ctx.github_run_id,github_run_attempt=1,approval_pin=self.ap,activation_pin=self.rp,budget_pin=self.bp)
        self.values={}
    def put(self,kind,d):
        raw=canonical(d);c=str(len(self.records)+1)*40;self.records[c,ac.PATHS[kind]]=raw
        return dict(commit=c,digest=sha(raw))
    def signed(self,b=None):b=self.body if b is None else b;return canonical(dict(body=b,signature=self.k.sign(canonical(b)).hex()))
    def read(self,c,p):return self.records[c,p]
    def bind(self,stage):
        t=self.t
        return dict(api=t.api,pg=t.pg,aws=t.aws,transport=t.transport,signer=t.sign,run_metadata=t.run_metadata)
    def runjob(self,stage,extra=None):
        env=self.values|{k:"synthetic" for k in cli.SECRETS[stage]}|(extra or {})
        def write(k,v):self.values[k.upper()]=v
        cli.run_stage(stage,env,self.ctx,reader=self.read,mailbox=lambda _:self.signed(),bind=self.bind,write=write,
         clock=self.t.clock,mono=self.t.mono,public_key=self.pub,eligibility=self.t.p.elig)
    def test_full_seven_job_interface(self):
        self.runjob("offline");self.assertEqual(self.t.pg_calls,[])
        self.runjob("authority");self.t.g=cli.unpack(self.values,"GRANT")
        for s in cli.JOBS[2:]:self.runjob(s)
        self.assertEqual(len(self.t.objects),329)
        self.assertEqual(cli.unpack(self.values,"COMPLETION")["receipt_sha"],sha(canonical(cli.unpack(self.values,"TERMINAL")["receipt"])))
    def test_pre_genesis(self):
        s=self.scope|{"seed_git_sha":"0"*40}
        b=dict(kind="PRE_GENESIS_APPROVAL",scope=s,runner_sha=self.ctx.runner_sha,code_sha=self.ctx.code_sha,approval_pin=self.ap)
        self.assertEqual(dc.pre_genesis(self.signed(b),self.read,self.ctx,self.t.clock,public_key=self.pub),s)
    def test_replay_and_wrong_key(self):
        for b in (self.body|{"github_run_id":self.ctx.github_run_id+1},self.body|{"github_run_attempt":2}):
            with self.assertRaises(ContractError):dc.activate(self.signed(b),self.read,self.ctx,self.t.clock,public_key=self.pub)
        with self.assertRaises(ContractError):dc.activate(self.signed(),self.read,self.ctx,self.t.clock,public_key="8"*64)
    def test_secret_boundary_and_disabled(self):
        with self.assertRaises(ContractError):self.runjob("offline",{"REALDEV_SIGNING_PKCS8_HEX":"synthetic"})
        with self.assertRaises(ContractError):cli.main("offline")
        self.assertEqual(self.t.pg_calls,[])
    def test_needs_digest_and_capsule_signature(self):
        self.runjob("offline")
        with self.assertRaises(ContractError):self.runjob("authority",{"CAPSULE_SHA":"0"*64})
        tampered=dc.decode(self.signed());tampered["body"]["github_run_attempt"]=2
        v,h=cli.encode(tampered)
        with self.assertRaises(ContractError):self.runjob("authority",{"CAPSULE":v,"CAPSULE_SHA":h})
        self.assertEqual(self.t.pg_calls,[])
    def test_mailbox_fixed(self):
        import base64
        raw=self.signed();path="real-dev/activation/mailbox/"+str(self.ctx.github_run_id)+".json"
        def req(method,url,body):
            self.assertEqual(method,"GET");self.assertIsNone(body);self.assertTrue(url.endswith(path+"?ref="+dc.MAILBOX))
            return dict(type="file",path=path,size=len(raw),encoding="base64",content=base64.b64encode(raw).decode())
        self.assertEqual(dc.read_mailbox(req,self.ctx),raw)
