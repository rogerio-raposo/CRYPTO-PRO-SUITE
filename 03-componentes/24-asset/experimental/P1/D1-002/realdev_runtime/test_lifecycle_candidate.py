import base64,copy,unittest
from unittest.mock import Mock,patch
import lifecycle_candidate as l
import real_dev_acquirer as a
from test_real_dev_pipeline import TestPipeline
from source_contract import canonical,sha,ContractError

class FakeGit:
    """Minimal in-memory Git object graph. No external I/O."""
    def __init__(self):
        self.tip=l.BASE;self.n=1;self.blobs={};self.trees={"a"*40:{"real-dev/preflight/52519052622.json":b"prior"}};self.commits={l.BASE:{"sha":l.BASE,"parents":[],"tree":{"sha":"a"*40}}};self.writes=[];self.move=False
    def ident(self):
        self.n+=1;return f"{self.n:040x}"
    def __call__(self,method,path,body):
        tail=path.removeprefix(l.ROUTE)
        if method=="GET":
            if tail.startswith("/git/ref/heads/"):return {"object":{"sha":self.tip}}
            if tail.startswith("/git/commits/"):return self.commits[tail.split("/")[-1]]
            if tail.startswith("/contents/"):
                path,ref=tail.removeprefix("/contents/").split("?ref=")
                return {"encoding":"base64","content":base64.b64encode(self.trees[self.commits[ref]["tree"]["sha"]][path]).decode()}
            if tail.startswith("/compare/"):
                left,right=tail.removeprefix("/compare/").split("...")
                old=self.trees[self.commits[left]["tree"]["sha"]]; new=self.trees[self.commits[right]["tree"]["sha"]]
                return {"ahead_by":1,"behind_by":0,"total_commits":1,"files":[{"filename":p,"status":"added" if p not in old else "modified"} for p in new if old.get(p)!=new[p]]}
        self.writes.append((method,tail,body))
        if tail=="/git/blobs":
            k=self.ident();self.blobs[k]=base64.b64decode(body["content"]);return {"sha":k}
        if tail=="/git/trees":
            k=self.ident();self.trees[k]=self.trees[body["base_tree"]]|{x["path"]:self.blobs[x["sha"]] for x in body["tree"]};return {"sha":k}
        if tail=="/git/commits":
            k=self.ident();self.commits[k]={"sha":k,"parents":[{"sha":x} for x in body["parents"]],"tree":{"sha":body["tree"]}}
            if self.move:self.tip="f"*40
            return {"sha":k}
        if method=="PATCH" and tail.startswith("/git/refs/heads/"):
            assert body["force"] is False
            assert self.commits[body["sha"]]["parents"]==[{"sha":self.tip}]
            self.tip=body["sha"];return {"object":{"sha":self.tip}}
        raise AssertionError((method,tail))

class LifecycleTest(unittest.TestCase):
    def setUp(self):
        # Reuse synthetic key and scope only, no acquire or network.
        self.p=TestPipeline("test_full_pipeline");self.p.setUp();self.addCleanup(self.p.doCleanups)
        pin=patch.object(l,"PUBLIC_PIN",self.p.scope["signing_pub"]);pin.start();self.addCleanup(pin.stop)
        import real_dev_runtime as runtime
        rp=patch.object(runtime,"PUBLIC_PIN",self.p.scope["signing_pub"]);rp.start();self.addCleanup(rp.stop)
        self.api=FakeGit();self.s0=self.p.scope|{"seed_git_sha":"0"*40}
        self.sign=lambda b:self.p.key.sign(b).hex()
        self.runner="b"*40;self.rid=123456
        self.run=dict(id=self.rid,run_attempt=1,event="workflow_dispatch",head_sha=self.runner,head_branch=l.RUNNER_BRANCH,path=l.WORKFLOW,repository={"full_name":l.REPO})
        self.jobs=[dict(name=n,id=i,run_id=self.rid,run_attempt=1,head_sha=self.runner,status="completed",conclusion="success") for n,i in (("executor",1),("verifier",2))]
    def seeded(self):
        s,sql=l.seed_candidate(self.api,self.s0,"2"*64)
        self.assertEqual(len(sql),2);self.assertIn("INSERT INTO cps_realdev_control.epoch",sql[0]);self.assertEqual(self.api.tip,s["seed_git_sha"])
        body=s|{"not_before":900,"expires":4400};g={"body":body,"signature":self.sign(canonical(body))}
        verified=dict(kind="REAL_DEV_VERIFIED_PREPARATION",epoch_id=s["epoch_id"],run_id=s["run_id"],scope_sha=s["scope_sha"],grant_sha=sha(canonical(g)),claim_head=a.expected_claim(s,sha(canonical(g))),manifest_sha="a"*64,raw_bytes=500,prepared_bytes=100,gap_occurrences=0,status="INDEPENDENT_PREPARATION_VERIFIED",formal_execution_authorized=False)
        return s,g,verified
    def terminal(self,s,g,v,**kwargs):
        args=dict(runner_sha=self.runner,run_id=self.rid,now=1000)
        return l.terminal_candidate(s,g,v,self.run,self.jobs,sha(canonical(v)),self.sign,**(args|kwargs))
    def test_full_lifecycle_anchor_and_finish(self):
        s,g,v=self.seeded();receipt,att=self.terminal(s,g,v)
        commit=l.publish_terminal(self.api,s,g,receipt,att,now=1000)
        pg=Mock()
        result=l.finish_candidate(self.api,pg,s,g,receipt,att,commit,now=1000)
        self.assertEqual(result,sha(canonical(receipt)));pg.assert_called_once();self.assertIn(".finish(",pg.call_args.args[1])
        self.assertEqual(sum(m=="PATCH" for m,_,_ in self.api.writes),2)
        self.assertEqual(self.api.trees[self.api.commits[commit]["tree"]["sha"]]["real-dev/preflight/52519052622.json"],b"prior")
    def test_moved_anchor_denies(self):
        self.api.move=True
        with self.assertRaises(ContractError):l.seed_candidate(self.api,self.s0,"2"*64)
        self.assertFalse(any(m=="PATCH" for m,_,_ in self.api.writes))
    def test_wrong_run_or_job_rejected(self):
        for field,value in (("event","push"),("run_attempt",2),("head_sha","c"*40),("head_branch","main"),("path","other")):
            with self.subTest(field=field):
                with self.assertRaises(ContractError):l.validate_run(self.run|{field:value},self.jobs,runner_sha=self.runner,run_id=self.rid)
        for bad in ([],[self.jobs[0],self.jobs[1]|{"conclusion":"failure"}],self.jobs+[self.jobs[1]], [self.jobs[0],self.jobs[1]|{"run_id":999}]):
            with self.assertRaises(ContractError):l.validate_run(self.run,bad,runner_sha=self.runner,run_id=self.rid)
    def test_wrong_digest_and_attestation(self):
        s,g,v=self.seeded()
        with self.assertRaises(ContractError):l.terminal_candidate(s,g,v,self.run,self.jobs,"0"*64,self.sign,runner_sha=self.runner,run_id=self.rid,now=1000)
        receipt,att=self.terminal(s,g,v)
        for bad in (att|{"signature":"0"*128},att|{"body":att["body"]|{"receipt_sha":"0"*64}},att|{"body":att["body"]|{"formal_execution_authorized":True}}):
            with self.assertRaises((ContractError,ValueError)):l.publish_terminal(self.api,s,g,receipt,bad,now=1000)
        self.assertEqual(sum(m=="PATCH" for m,_,_ in self.api.writes),1)
    def test_terminal_wrong_tree_and_head_deny_sql(self):
        s,g,v=self.seeded();receipt,att=self.terminal(s,g,v);commit=l.publish_terminal(self.api,s,g,receipt,att,now=1000)
        pg=Mock();self.api.trees[self.api.commits[commit]["tree"]["sha"]]["unrelated"]=b"x"
        with self.assertRaises(ContractError):l.finish_candidate(self.api,pg,s,g,receipt,att,commit,now=1000)
        pg.assert_not_called()
        self.api.trees[self.api.commits[commit]["tree"]["sha"]].pop("unrelated");self.api.tip="f"*40
        with self.assertRaises(ContractError):l.finish_candidate(self.api,pg,s,g,receipt,att,commit,now=1000)
        pg.assert_not_called()
    def test_expired_grant_denies_terminal(self):
        s,g,v=self.seeded()
        with self.assertRaises(ContractError):self.terminal(s,g,v,now=4400)
