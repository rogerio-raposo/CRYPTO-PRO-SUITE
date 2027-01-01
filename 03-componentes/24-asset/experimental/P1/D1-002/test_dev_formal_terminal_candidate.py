"""Offline separate role and CAS API rehearsal, no market/network/credentials."""
import base64
import copy
import tempfile
import unittest
from pathlib import Path
from dev_formal_terminal_candidate import (
    verify_result_stage,sign_stage,complete_stage,publish_stage,ReceiptAnchorCandidate,
    ANCHOR_BRANCH,REPO,_git_blob,live_entry,
)
from dev_formal_pg_candidate import bind_tls_candidate
from dev_formal_ports_candidate import Binding, ControlPortCandidate, FormalOutputCandidate,activation_candidate,IDENTITY,CLAIM
from dev_runtime_candidate import CandidateError,canonical,sha,scope_digest,MANIFEST
from dev_selection_candidate import _result,_read_fixture,SPEC
from dev_formal_flow_candidate import _ClaimProof,_input_context
from synthetic_gate import read_spec
from test_dev_analytical_candidate import fixture
import test_dev_formal_ports_candidate as ports

class GitMock:
    def __init__(self,raw,pin):
        self.raw,self.pin=raw,pin;self.path='receipts/asset-dev/'+pin+'.json'
        self.old='a'*40;self.current=self.old;self.tree='b'*40;self.new='c'*40;self.next_tree='d'*40
        self.calls=[];self.race=False;self.bad_diff=False;self.bad_parent=False
    def __call__(self,method,path,data):
        self.calls.append((method,path,data));path=path.removeprefix('/repos/'+REPO)
        if path=='/git/ref/heads/'+ANCHOR_BRANCH:
            return {'ref':'refs/heads/'+ANCHOR_BRANCH,'object':{'type':'commit','sha':self.current}}
        if path=='/git/commits/'+self.old:
            return {'sha':self.old,'tree':{'sha':self.tree}}
        if path=='/git/trees':
            assert method=='POST' and data=={'base_tree':self.tree,'tree':[{'path':self.path,'mode':'100644','type':'blob','content':self.raw.decode()}]}
            return {'sha':self.next_tree}
        if path=='/git/commits':
            assert data['parents']==[self.old] and data['tree']==self.next_tree
            return {'sha':self.new}
        if path=='/git/commits/'+self.new:
            return {'sha':self.new,'tree':{'sha':self.next_tree},'parents':[{'sha':self.old if not self.bad_parent else 'e'*40}]}
        if path=='/compare/'+self.old+'...'+self.new:
            return {'status':'ahead','ahead_by':1,'behind_by':0,'files':[{'filename':self.path,'status':'added' if not self.bad_diff else 'modified','sha':_git_blob(self.raw)}]}
        if path=='/contents/'+self.path+'?ref='+self.new:
            return {'type':'file','path':self.path,'encoding':'base64','size':len(self.raw),'content':base64.b64encode(self.raw).decode(),'sha':_git_blob(self.raw)}
        if path=='/git/refs/heads/'+ANCHOR_BRANCH:
            assert method=='PATCH' and data=={'sha':self.new,'force':False}
            if self.race:raise CandidateError('simulated non-fast-forward')
            self.current=self.new;return {'object':{'sha':self.new}}
        raise AssertionError((method,path))

class TerminalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m,blobs=fixture();raw=canonical(m);pin=sha(raw)
        reads=[]
        def read(p):reads.append(p);return blobs[p]
        cls.cells=_read_fixture(raw,pin,m['identity'],_ClaimProof(m['identity'],pin),read)
        cls.read_count=len(reads)
        # Full measured synthetic detector evidence, no CP90 data. Relabel ONLY
        # artificial test envelope to exercise formal-shaped transport.
        cls.synthetic=_result(read_spec(SPEC),cls.cells,m['identity'],pin,mode='SYNTHETIC_ONLY')

    def setUp(self):
        t=ports.FormalPortsTests();t.setUp();self.t=t
        a=activation_candidate(t.s,t.plan|{'max_total_bytes':8*1024*1024},t.c,
                               t.o|{'max_total_bytes':8*1024*1024});self.a=a
        r=copy.deepcopy(self.synthetic)
        ctx=_input_context(t.s,t.e,a['claim_head'],self.cells)
        r.update(mode=t.s['mode'],identity=t.s['authorization_id'],manifest_sha256=MANIFEST,admission=ctx)
        r['result_sha256']=sha(canonical({k:v for k,v in r.items() if k!='result_sha256'}))
        self.r=r
        self.port=FormalOutputCandidate(a,t.transport)
        h=r['result_sha256'];pin=self.port.publish('RESULT',h,{'result.json':r},t.state)
        self.d={'evidence':t.e,'claim_head':a['claim_head'],'result_sha256':h,'package_sha256':pin,'input_sha256':ctx['input_sha256']}
        self.done=t.state|{'status':'COMPLETE','package_sha256':pin}

    def proof(self):return verify_result_stage(self.a,self.d,reader=self.port,control_reader=lambda:self.t.state)
    def terminal(self):return sign_stage(self.a,self.d,self.proof(),self.t.sk.sign)
    def anchor(self,terminal):
        g=GitMock(terminal['raw'],terminal['pin'])
        return g,ReceiptAnchorCandidate(g,self.a['signer_public'])

    def test_full_staged_rehearsal(self):
        self.assertEqual(self.read_count,64)
        self.assertEqual(self.r['selection']['status'],'INCONCLUSIVE')
        p=self.proof();self.assertEqual(set(p),{'verified','body'})
        terminal=sign_stage(self.a,self.d,p,self.t.sk.sign)
        self.assertEqual(complete_stage(self.a,terminal,ControlPortCandidate(self.a,self.t.transport)),self.d['package_sha256'])
        g,a=self.anchor(terminal)
        out=publish_stage(self.a,terminal,control_reader=lambda:self.done,anchor=a,expected_head=g.old)
        self.assertEqual(out['commit'],g.new)
        self.assertEqual(sum(m=='PATCH' for m,_,_ in g.calls),1)
        self.assertNotIn(b'groups',terminal['raw'])
        self.assertNotIn(b'evidence',terminal['raw'])

    def test_invalid_scope_input_or_signature_before_complete(self):
        with self.assertRaises(CandidateError):verify_result_stage(self.a,self.d|{'input_sha256':'e'*64},reader=self.port,control_reader=lambda:self.t.state)
        with self.assertRaises(CandidateError):verify_result_stage(self.a,self.d,reader=self.port,control_reader=lambda:self.done)
        with self.assertRaises(CandidateError):sign_stage(self.a,self.d,self.proof(),lambda b:b'x'*64)
        terminal=self.terminal()
        with self.assertRaises(CandidateError):complete_stage(self.a,terminal|{'pin':'9'*64},ControlPortCandidate(self.a,self.t.transport))
        self.assertFalse(any(role=='analytic_finalize' for role,_ in self.t.calls))
        with self.assertRaises(RuntimeError):live_entry()

    def test_anchor_rejects_before_patch_and_no_retry(self):
        terminal=self.terminal()
        for bad in ('bad_diff','bad_parent','race'):
            g,a=self.anchor(terminal);setattr(g,bad,True)
            with self.assertRaises(CandidateError):publish_stage(self.a,terminal,control_reader=lambda:self.done,anchor=a,expected_head=g.old)
            self.assertEqual(sum(m=='PATCH' for m,_,_ in g.calls),int(bad=='race'))
            self.assertEqual(g.current,g.old)
        g,a=self.anchor(terminal)
        with self.assertRaises(CandidateError):publish_stage(self.a,terminal,control_reader=lambda:self.t.state,anchor=a,expected_head=g.old)
        self.assertFalse(g.calls)

class DriverTests(unittest.TestCase):
    def test_direct_tls_pinned_and_no_secret_before_call(self):
        b=Binding('analytic_claim','claim_user','control_db')
        host='ep-test.us-east-1.aws.neon.tech'
        secret={'host':host,'database':b.database,'user':b.login,'password':'ARTIFICIAL'}
        with tempfile.TemporaryDirectory() as tmp:
            ca=Path(tmp)/'ca';ca.write_bytes(b'ARTIFICIAL CA');pin=sha(ca.read_bytes())
            env={};calls=[]
            db=ports.DB((b.login,b.login,b.database),[('a'*64,)])
            def connect(**kw):calls.append(kw);return db
            port=bind_tls_candidate(b,host,secret,ca,pin,connect=connect,environment=env)
            self.assertEqual(calls,[])
            port('analytic_claim',CLAIM,(1,)*5)
            self.assertEqual(calls[0]['sslmode'],'verify-full')
            self.assertEqual(calls[0]['host'],host)
            self.assertEqual(calls[0]['sslrootcert'],str(ca))
            self.assertFalse(calls[0]['autocommit'])
            self.assertEqual(calls[0]['gssencmode'],'disable')
            self.assertEqual(db.calls[0],(IDENTITY,None))
            env['PGHOSTADDR']='127.0.0.1'
            with self.assertRaises(CandidateError):port('analytic_claim',CLAIM,(1,)*5)
            self.assertEqual(len(calls),1)
            with self.assertRaises(CandidateError):bind_tls_candidate(b,host,secret,ca,pin,connect=connect,environment=env)
            env.clear();ca.write_bytes(b'drift')
            with self.assertRaises(CandidateError):port('analytic_claim',CLAIM,(1,)*5)
            self.assertEqual(len(calls),1)

if __name__=='__main__':unittest.main()
