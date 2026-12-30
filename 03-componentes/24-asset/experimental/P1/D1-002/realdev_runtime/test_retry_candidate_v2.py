import unittest
from unittest.mock import Mock
import lifecycle_candidate as life
import production_ports as ports
import real_dev_acquirer as a
import real_dev_transport_v2 as t
import retry_candidate_v2 as c
from source_contract import EXPERIMENT,ELIGIBILITY_SHA,ContractError

class RetryTest(unittest.TestCase):
    def scope(self,**kw):
        s=dict(epoch_id="REAL-DEV-CANDIDATE-02",run_id="2"*32,experiment=EXPERIMENT,mode=a.AUTHORITY_MODE,
            phase="DEV",is_authorization=True,formal_execution_authorized=False,plan_sha=a.PLAN_SHA,
            eligibility_sha=ELIGIBILITY_SHA,code_sha="3"*64,signing_pub=a.PUBLIC_PIN,
            audience="DEV_PREPARATION_ONLY",seed_git_sha="4"*40)|kw
        return s|dict(scope_sha=a.scope_hash(s),seed_head=a.seed_hash(s))
    def test_consumed_identity_rejected_before_binding(self):
        b=Mock();r=Mock()
        for kw in ({"epoch_id":c.OLD_EPOCH},{"run_id":c.OLD_RUN},{"seed_git_sha":c.OLD_GENESIS},{"seed_git_sha":"0"*40}):
            with self.assertRaises(ContractError):c.candidate_bind("execute",scope=self.scope(**kw),code_sha="3"*64,request=r,bind=b)
        b.assert_not_called();r.assert_not_called()
    def test_only_fixed_nonforced_ref(self):
        r=Mock();f=c.next_anchor_request(r)
        f("GET",ports.ROOT+"/git/ref/heads/"+life.BRANCH,None)
        r.assert_called_once_with("GET",ports.ROOT+"/git/ref/heads/"+c.NEXT_ANCHOR,None)
        p={"sha":"a"*40,"force":False};f("PATCH",ports.ROOT+"/git/refs/heads/"+life.BRANCH,p)
        r.assert_called_with("PATCH",ports.ROOT+"/git/refs/heads/"+c.NEXT_ANCHOR,p)
        for method,path,body in [("PATCH",ports.ROOT+"/git/refs/heads/"+life.BRANCH,p|{"force":True}),("GET",ports.ROOT+"/git/ref/heads/"+c.NEXT_ANCHOR,None),("GET",ports.ROOT+"/git/ref/heads/main",None)]:
            with self.assertRaises(ContractError):f(method,path,body)
        self.assertEqual(r.call_count,2)
    def test_inactive_binding_no_io(self):
        r=Mock();p=c.candidate_bind("execute",scope=self.scope(),code_sha="3"*64,request=r)
        self.assertIs(p["transport"].transport,t.bounded_get_candidate)
        self.assertEqual(set(p),{"api","pg","aws","transport"})
        r.assert_not_called()
        v=c.candidate_bind("verify",scope=self.scope(),code_sha="3"*64,request=r)
        self.assertNotIn("transport",v);r.assert_not_called()
        with self.assertRaises(RuntimeError):c.live_entry()
        self.assertEqual(len(c.candidate_digest()),64)
if __name__=="__main__":unittest.main()
