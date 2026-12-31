"""Artificial technical rehearsal uses actual protocol, injected SQL/Git only."""
import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import dev_hosted_validation_candidate as h
from dev_runtime_candidate import CandidateError, canonical, sha, scope_digest
from dev_formal_terminal_candidate import ReceiptAnchorCandidate
from test_dev_runtime_candidate import test_scope
from test_dev_relational_output_candidate import MockOutput
import test_dev_formal_terminal_candidate as terminal_tests
import tempfile
from pathlib import Path

class HostedValidationTests(unittest.TestCase):
    def setUp(self):
        self.s=test_scope(h.FIXTURE_MANIFEST)|{'adjudication':h.FIXTURE_ADJUDICATION}
        self.sk=Ed25519PrivateKey.generate()
        self.record={'kind':'OWNER_TECHNICAL_VALIDATION_RECORDED','decision':'ONE_ARTIFICIAL_CONNECTED_VALIDATION',
            'scope':self.s,'issued_at':1,'expires_at':100,'decision_reference':'ARTIFICIAL TEST NOT AUTHORIZATION',
            'cap':h.TECH_CAP,'signer_public':self.sk.public_key().public_bytes_raw().hex(),'anchor_head':'a'*40}
        self.raw=canonical(self.record);self.pin=sha(self.raw)
        self.identity={k:self.s[k] for k in ('runner_sha','code_sha','config_sha','dependencies_sha')}
        self.run={'id':123,'run_attempt':1,'event':'workflow_dispatch','path':h.WORKFLOW,'status':'in_progress',
                  'head_sha':self.s['runner_sha'],'repository':{'full_name':h.REPO},'head_repository':{'full_name':h.REPO},
                  'actor':{'login':h.ACTOR},'triggering_actor':{'login':h.ACTOR}}
        c={'authorization_id':self.s['authorization_id'],'scope_sha':scope_digest(self.s)}
        self.c=c|{'approval_sha':self.pin,'freeze_sha':None,'runner_sha':self.s['runner_sha'],'purpose':self.s['purpose'],'status':'AUTHORIZED_UNCLAIMED'}
        self.o=c|{'purpose':self.s['purpose'],'active':True,'max_total_bytes':h.TECH_CAP}
        self.a=self.admit()
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.output=MockOutput(Path(tmp.name)/'output.sqlite',self.s,h.TECH_CAP)
        self.state=None

    def admit(self,**kw):
        args=dict(raw=self.raw,pin=self.pin,scope=self.s,identity=self.identity,run=self.run,now=10,
                  control_seed=self.c,output_seed=self.o)|kw
        return h.admit(**args)

    def call(self,role,q,args):
        if role=='analytic_claim':
            if self.state is not None:raise CandidateError('duplicate claim')
            self.state=self.a['evidence']|{'claim_head':self.a['claim_head'],'status':'CLAIMED','package_sha256':None}
            return self.a['claim_head']
        if role=='analytic_finalize':
            if self.state['status']!='CLAIMED':raise CandidateError('duplicate completion')
            self.state=self.state|{'status':'COMPLETE','package_sha256':args[-1]}
            return args[-1]
        if role=='analytic_verify':
            return tuple(self.state[k] for k in ('scope_sha','approval_sha','authorization_id','run_id','attempt','claim_head','status','package_sha256'))
        return self.output(role,q,args)

    def test_complete_artificial_path(self):
        self.assertEqual(h.claim_stage(self.a,self.call),self.a['claim_head'])
        with self.assertRaises(CandidateError):h.claim_stage(self.a,self.call)
        d=h.publish_result(self.a,self.state,self.call)
        with self.assertRaises(CandidateError):h.publish_result(self.a,self.state,self.call)
        v=h.verify_result(self.a,d,self.state,self.call)
        t=h.sign_result(self.a,d,v,self.sk.sign)
        with self.assertRaises(CandidateError):h.complete_result(self.a,t|{'pin':'9'*64},self.call)
        self.assertEqual(h.complete_result(self.a,t,self.call),d['package_sha256'])
        g=terminal_tests.GitMock(t['raw'],t['pin']);g.path='receipts/asset-dev/technical/'+t['pin']+'.json'
        a=ReceiptAnchorCandidate(g,self.a['signer_public'],technical=True)
        self.assertEqual(h.publish_receipt(self.a,t,self.state,a),g.new)
        pin=h.publish_review(self.a,t,self.state,self.call)
        w=h.verify_review(self.a,t,self.state,pin,self.call)
        delivered=h.deliver(self.a,w,self.call)
        ans=h.submit_answers(self.a,t,self.state,w,delivered,self.call)
        self.assertEqual(h.verify_answers(self.a,t,self.state,w,ans,self.call)['stage'],'ANSWERS')
        with self.assertRaises(CandidateError):h.submit_answers(self.a,t,self.state,w,delivered,self.call)

    def test_dag_dispatch_only_one_role_and_metadata(self):
        outputs={'admit':{'scope_sha':scope_digest(self.s),'approval_sha':self.pin}}
        rows=[{'name':'admit','id':1,'run_id':123,'run_attempt':1,'head_sha':self.s['runner_sha'],
               'status':'completed','conclusion':'success'}]
        roles=[]
        for stage,(needs,role) in list(h.JOBS.items())[1:]:
            row={'name':stage,'id':len(rows)+1,'run_id':123,'run_attempt':1,'head_sha':self.s['runner_sha'],
                 'status':'in_progress','conclusion':None}
            rows.append(row)
            def provider(r):
                roles.append(r);self.assertEqual(r,role)
                if r=='runtime_signer':return self.sk.sign
                if r=='git_publisher':
                    t=h._unpack_terminal(outputs['sign']);g=terminal_tests.GitMock(t['raw'],t['pin'])
                    g.path='receipts/asset-dev/technical/'+t['pin']+'.json'
                    return ReceiptAnchorCandidate(g,self.a['signer_public'],technical=True)
                return self.call
            out=h.stage_dispatch(self.a,stage,{n:outputs[n] for n in needs},{'total_count':len(rows),'jobs':rows},provider)
            self.assertLess(len(canonical(out)),16384)
            outputs[stage]=out
            row.update(status='completed',conclusion='success')
        self.assertEqual(outputs['answer_verify']['status'],'ARTIFICIAL_TECHNICAL_VALIDATION_PROTOCOL_PASS')
        self.assertEqual(len(roles),len(h.JOBS)-1)
        self.assertFalse(outputs['answer_verify']['formal_execution_authorized'])

    def test_admission_contraprove(self):
        for kwargs in ({'pin':'e'*64},{'now':100},{'run':self.run|{'run_attempt':2}},
                       {'run':self.run|{'path':'other'}},{'identity':self.identity|{'code_sha':'9'*64}},
                       {'output_seed':self.o|{'max_total_bytes':1}},
                       {'scope':self.s|{'dataset_manifest':'a'*64}}):
            with self.assertRaises(CandidateError):self.admit(**kwargs)
        with self.assertRaises(RuntimeError):h.live_entry()

    def test_needs_and_role_bound_before_secret(self):
        def job(name,i,status,conclusion):
            return {'name':name,'id':i,'run_id':123,'run_attempt':1,'head_sha':self.s['runner_sha'],
                    'status':status,'conclusion':conclusion}
        rows=[job('admit',1,'completed','success'),job('claim',2,'in_progress',None)]
        api={'total_count':2,'jobs':rows};calls=[]
        self.assertEqual(h.bind_role(self.a,'claim',api,lambda x:(calls.append(x),x)[1]),'analytic_claim')
        self.assertEqual(calls,['analytic_claim'])
        for bad in ([rows[0]|{'conclusion':'failure'},rows[1]], [rows[0],rows[1]|{'run_id':456}],
                    [rows[0],rows[1]|{'name':'complete'}]):
            with self.assertRaises(CandidateError):h.bind_role(self.a,'claim',{'total_count':2,'jobs':bad},lambda x:calls.append(x))
        self.assertEqual(calls,['analytic_claim'])

if __name__=='__main__':unittest.main()
