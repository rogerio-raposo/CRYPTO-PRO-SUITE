"""Exercise production stage composition using only in-memory SQL/Git/S3 ports."""
import json,copy,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import production_stages as ps
import real_dev_runtime as r
import lifecycle_candidate as life
import real_dev_acquirer as a
from test_lifecycle_candidate import LifecycleTest
from test_real_dev_pipeline import TestPipeline
from real_dev_contract import source_plan
from real_dev_verifier import verify_preparation
from source_contract import canonical,sha,ContractError

class StageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):TestPipeline.setUpClass()
    def setUp(self):
        self.t=LifecycleTest("test_full_lifecycle_anchor_and_finish");self.t.setUp();self.addCleanup(self.t.doCleanups)
        self.p=self.t.p;self.api=self.t.api
        self.ctx=ps.RunContext(self.t.runner,self.t.rid,"2"*64)
        self.s,_=life.seed_candidate(self.api,self.t.s0,self.ctx.code_sha)
        self.sign=self.t.sign;self.objects={};self.pg_calls=[];self.aws_calls=[];self.sql={}
        self.sql[r.CONTROL+".epoch"]=[self.s]
        self.sql[r.DEV+".run_scope"]=[r.expected_scope(self.s)]
        self.sql[r.DEV+".pair_scope"]=[{"asset":x["asset"],"month":x["month"]} for x in source_plan()]
        self.g=None;self.clock=lambda:1000;self.mono=lambda:0
    def gate(self,stage,s,ctx):
        return dict(stage=stage,scope_sha=s["scope_sha"],seed_git_sha=s["seed_git_sha"],runner_sha=ctx.runner_sha,
                    github_run_id=ctx.github_run_id,code_sha=ctx.code_sha,formal_execution_authorized=False,approval_evidence_sha="9"*64)
    def pg(self,role,q):
        self.pg_calls.append((role,q))
        if q.startswith("SELECT "+r.CONTROL+".issue("):
            self.assertEqual(role,"authority");return "ISSUED"
        if q.startswith("SELECT "+r.CONTROL+".claim("):
            self.assertEqual(role,"claim");self.assertIsNotNone(self.g)
            gsha=sha(canonical(self.g));claim=a.expected_claim(self.s,gsha)
            self.sql[r.CONTROL+".state"]=[dict(epoch_id=self.s["epoch_id"],status="CLAIMED",grant_sha=gsha,
                    not_before=self.g["body"]["not_before"],expires=self.g["body"]["expires"],claim_head=claim,manifest_sha=None,receipt_sha=None)]
            self.sql[r.CONTROL+".event"]=[dict(seq=1,action="ISSUE",event_head=gsha),dict(seq=2,action="CLAIM",event_head=claim)]
            return claim
        if q.startswith("BEGIN;"):
            self.assertEqual(role,"dev_ingest");self.assertTrue(q.endswith("COMMIT;"))
            prefix=a.prefix(self.s)
            raw={k[len(prefix+"raw/"):]:v for k,v in self.objects.items() if k.startswith(prefix+"raw/")}
            prepared={k[len(prefix+"prepared/"):]:v for k,v in self.objects.items() if k.startswith(prefix+"prepared/")}
            expected=verify_preparation(raw,prepared,self.p.elig,run_id=self.s["run_id"])|{"claim_head":a.expected_claim(self.s,sha(canonical(self.g)))}
            for table,rows in r.metadata(self.s,expected).items():
                self.assertIn("INSERT INTO "+r.DEV+"."+table,q)
                self.sql[r.DEV+"."+table]=rows
            return ""
        if q.startswith("SELECT "+r.CONTROL+".finish("):
            self.assertEqual(role,"authority");return "FINISHED"
        table=q.split(" FROM ")[-1].split(" WHERE ")[0]
        self.assertIn(role,("dev_ingest","dev_verify","control_verify"))
        return json.dumps(self.sql[table])
    def aws(self,mode,args):
        self.aws_calls.append((mode,args[1]));op=args[1]
        if op=="list-objects-v2":
            prefix=args[args.index("--prefix")+1]
            return json.dumps({"IsTruncated":False,"Contents":[{"Key":k,"Size":len(v)} for k,v in self.objects.items() if k.startswith(prefix)]})
        name=args[args.index("--key")+1]
        if op=="put-object":
            self.assertEqual(mode,"RW");self.assertEqual(args[-2:],["--if-none-match","*"]);self.assertNotIn(name,self.objects)
            self.objects[name]=Path(args[args.index("--body")+1]).read_bytes();return b"{}"
        self.assertEqual(mode,"RO");self.assertEqual(op,"get-object")
        data=self.objects[name];i=args.index("--range")
        self.assertEqual(args[i+1],f"bytes=0-{len(data)-1}");Path(args[i+2]).write_bytes(data)
        return json.dumps({"ContentLength":len(data),"ContentRange":f"bytes 0-{len(data)-1}/{len(data)}"})
    def transport(self,url,cap,*,deadline):
        self.assertEqual(deadline,1800);self.assertEqual(sum("."+ "claim(" in q for _,q in self.pg_calls),1)
        data=self.p.urls[url];self.assertLessEqual(len(data),cap);return data
    def issue(self):
        self.g=ps.issue_stage(self.s,self.ctx,self.api,self.pg,self.sign,gate=self.gate,now=1000,expires=4400)
    def execute(self,**kw):
        return ps.execute_stage(self.s,self.g,self.ctx,self.api,self.pg,self.aws,self.transport,self.p.elig,
            **(dict(gate=self.gate,budget_reader=lambda *_:self.p.budget,wall=self.clock,mono=self.mono)|kw))
    def verify(self,evidence):
        return ps.verify_stage(self.s,self.g,self.ctx,self.api,self.pg,self.aws,self.p.elig,evidence,gate=self.gate,wall=self.clock)
    def run_metadata(self,ctx):return self.t.run,self.t.jobs
    def test_full_stage_pipeline(self):
        self.assertEqual(ps.seed_plan(self.t.s0,self.ctx),canonical(r.scope_seed_doc(self.t.s0)))
        self.assertEqual(len(ps.admin_seed_text(self.s,self.ctx,self.api,gate=self.gate)),2);self.assertEqual(self.pg_calls,[])
        self.issue();e=self.execute();self.assertEqual(len(self.objects),329)
        v=self.verify(e);self.assertEqual(sum(x==("RO","get-object") for x in self.aws_calls),329)
        receipt,att=ps.sign_stage(self.s,self.g,self.ctx,self.api,v,sha(canonical(v)),self.sign,self.run_metadata,gate=self.gate,now=1000)
        commit=ps.publish_stage(self.s,self.g,self.ctx,self.api,receipt,att,self.run_metadata,gate=self.gate,now=1000)
        rs=ps.finish_stage(self.s,self.g,self.ctx,self.api,self.pg,receipt,att,commit,self.run_metadata,gate=self.gate,now=1000)
        self.assertEqual(rs,sha(canonical(receipt)));self.assertIn(".finish(",self.pg_calls[-1][1])
    def test_denied_gate_and_budget_before_claim(self):
        self.issue();before=len(self.pg_calls)
        for kw in ({"gate":None},{"gate":lambda *_:True},{"gate":lambda *x:self.gate(*x)|{"runner_sha":"0"*40}},{"budget_reader":lambda *_:self.p.budget|{"egress_available":0}}):
            with self.assertRaises(ContractError):self.execute(**kw)
        self.assertEqual(len(self.pg_calls),before);self.assertEqual(self.objects,{})
    def test_read_only_roles(self):
        pg=Mock();aws=Mock();api=Mock()
        for attempt in (lambda:ps.role_port(pg,{"control_verify"})("authority","SELECT 1;"),
            lambda:ps.storage_port(aws,"RO")("RO",["s3api","put-object"]),lambda:ps.read_anchor(api)("PATCH","foo",{})):
            with self.assertRaises(ContractError):attempt()
        pg.assert_not_called();aws.assert_not_called();api.assert_not_called()
    def test_bad_range_and_executor_mismatch(self):
        self.issue();e=self.execute()
        with self.assertRaises(ContractError):self.verify(e|{"raw_bytes":0})
        real=self.aws
        def bad(mode,args):
            result=real(mode,args)
            if args[1]=="get-object":
                d=json.loads(result);d["ContentRange"]="bytes 0-0/0";return json.dumps(d)
            return result
        with patch.object(self,"aws",bad):
            with self.assertRaises(ContractError):self.verify(e)
    def test_moved_anchor_denied_before_issue(self):
        self.api.tip="f"*40
        with self.assertRaises(ContractError):self.issue()
        self.assertEqual(self.pg_calls,[])
    def test_disabled(self):
        with self.assertRaises(ContractError):ps.live_entry()
