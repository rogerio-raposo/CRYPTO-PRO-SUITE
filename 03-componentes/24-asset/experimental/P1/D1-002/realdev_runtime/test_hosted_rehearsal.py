import unittest,copy
from unittest.mock import patch
import hosted_rehearsal as h
import lifecycle_candidate as life
from source_contract import ContractError,canonical,sha
class HostedTest(unittest.TestCase):
    def setUp(self):
        self.runner="a"*40;self.rid=123
        self.run=dict(id=self.rid,run_attempt=1,event="workflow_dispatch",head_sha=self.runner,head_branch=life.RUNNER_BRANCH,path=life.WORKFLOW,repository={"full_name":life.REPO})
        self.jobs=[dict(name=n,id=i,run_id=self.rid,head_sha=self.runner,status="completed" if n!="publisher" else "in_progress",conclusion="success" if n!="publisher" else None) for i,n in enumerate(sorted(h.NAMES),1)]
    def read(self,path):
        return {"jobs":self.jobs,"total_count":len(self.jobs)} if "attempts/1/jobs" in path else self.run
    def test_attempt_specific_metadata(self):
        r,j=h.trusted_metadata(self.read,self.runner,self.rid)
        self.assertEqual(r,self.run);self.assertTrue(all(x["run_attempt"]==1 for x in j))
    def test_metadata_denials(self):
        originals=copy.deepcopy(self.jobs)
        for field,val in (("run_attempt",2),("head_sha","b"*40),("run_id",5),("conclusion","failure")):
            self.jobs=copy.deepcopy(originals);self.jobs[0][field]=val
            with self.assertRaises(ContractError):h.trusted_metadata(self.read,self.runner,self.rid)
        self.jobs=originals[:-1]
        with self.assertRaises(ContractError):h.trusted_metadata(self.read,self.runner,self.rid)
    def test_needs_and_encoding(self):
        v={"a":1};d=sha(canonical(v));self.assertEqual(h.decode(h.encode(v)),v)
        h.input_digest({"X":d},"X",d)
        with self.assertRaises(ContractError):h.input_digest({"X":"0"*64},"X",d)
    def test_context_and_secret_denial(self):
        e=dict(GITHUB_REPOSITORY=life.REPO,GITHUB_REF="refs/heads/"+life.RUNNER_BRANCH,GITHUB_RUN_ATTEMPT="1",GITHUB_EVENT_NAME="workflow_dispatch",GITHUB_SHA=self.runner,EXPECTED_RUNNER_SHA=self.runner,GITHUB_RUN_ID=str(self.rid))
        self.assertEqual(h.identity(e),(self.runner,self.rid))
        with self.assertRaises(ContractError):h.identity(e|{"REALDEV_FAKE":"test"})
    def test_fixture_cross_job(self):
        p,api,s,g,sign=h.build(self.runner,self.rid)
        try: d,_=h.pipeline(p,s,g,verify=False);auth=h.authority_digest(s,g,self.runner,self.rid)
        finally:p.doCleanups()
        p,api,s,g,sign=h.build(self.runner,self.rid)
        try:
            self.assertEqual(auth,h.authority_digest(s,g,self.runner,self.rid))
            other,v=h.pipeline(p,s,g,verify=True);self.assertEqual(d,other);self.assertFalse(v["formal_execution_authorized"])
        finally:p.doCleanups()
