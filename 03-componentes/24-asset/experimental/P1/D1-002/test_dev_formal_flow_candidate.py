"""Offline workflow composition with actual synthetic fixtures and mock roles."""
import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from dev_formal_flow_candidate import (
    execute_synthetic_candidate, finalize_synthetic_candidate, review_synthetic_candidate,
    authorize_formal_plan, formal_entry, _real_cells_from_supplied_bytes, ControlStateReader, submit_synthetic_answers,
    _real_selection_candidate, _real_review_candidate, verify_signed_receipt, WORKFLOW, REPO, ACTOR,
)
from dev_runtime_candidate import approval, SqlAuthority, CandidateError, MANIFEST, DECISION
from dev_relational_output_candidate import OutputSqlPort
from dev_review_candidate import _profiles, scope, replay, single, dev_references, GROUPS, CELLS, compose_all
from test_dev_runtime_candidate import MockPG, test_scope, grant
from test_dev_relational_output_candidate import MockOutput
from dev_analytical_candidate import sha
from phase_control_d1002 import canonical
import test_dev_review_candidate as review_fixture
from test_dev_analytical_candidate import fixture


class Anchor:
    """Deterministic in-memory non-forced CAS surrogate, not GitHub."""
    def __init__(self):self.current='a'*40;self.store={};self.calls=0
    def head(self):return self.current
    def publish(self,old,raw,*,force):
        self.calls+=1
        if force or old!=self.current:raise CandidateError('CAS denied')
        new=sha(old.encode()+raw)[:40];self.store[new]=raw;self.current=new;return new
    def read(self,commit):return self.store[commit]


class FlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        review_fixture.TestReviewCandidate.setUpClass()
        cls.manifest=review_fixture.TestReviewCandidate.raw;cls.pin=review_fixture.TestReviewCandidate.pin
        cls.identity=review_fixture.TestReviewCandidate.m['identity'];cls.blobs=review_fixture.TestReviewCandidate.blobs
        cls.pid=review_fixture.TestReviewCandidate.pid

    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
        self.s=test_scope(self.pin);self.cap=2**20
        self.raw,self.owner_pin,self.run=grant(self.s)
        self.e=approval(self.raw,self.owner_pin,self.s,10,self.run)
        self.pg=MockPG(self.root/'control.sqlite',self.e)
        self.out=MockOutput(self.root/'output.sqlite',self.s,self.cap)
        self.anchor=Anchor();self.sk=Ed25519PrivateKey.generate()
        self.public=self.sk.public_key().public_bytes_raw().hex()
        self.reads=[]

    def port(self,*allowed):
        def call(role,query,args):
            if role not in allowed:raise CandidateError('mock job-role denial')
            return self.out(role,query,args)
        return OutputSqlPort(call)

    def authority(self,*allowed):
        def call(role,query):
            if role not in allowed:raise CandidateError('mock control-role denial')
            return self.pg(role,query)
        return SqlAuthority(call)

    def control(self):
        with sqlite3.connect(self.pg.path) as db:
            row=db.execute('SELECT id,run,head,terminal FROM claim').fetchone()
        if not row:return None
        return {'scope_sha':self.e['scope_sha'],'approval_sha':self.e['approval_sha'],'authorization_id':row[0],
                'run_id':row[1],'attempt':1,'claim_head':row[2],'status':'COMPLETE' if row[3] else 'CLAIMED',
                'package_sha256':row[3]}

    def independent_control(self):
        def call(role,q,params):
            self.assertEqual(role,'analytic_verify');self.assertEqual(q,ControlStateReader.QUERY)
            self.assertEqual(params,(self.s['authorization_id'],))
            state=self.control()
            return tuple(state[k] for k in ('scope_sha','approval_sha','authorization_id','run_id','attempt',
                         'claim_head','status','package_sha256'))
        return ControlStateReader(call,self.s['authorization_id'])()

    def read(self,path):
        self.assertEqual(self.control()['status'],'CLAIMED' if not self.anchor.calls else 'COMPLETE')
        self.reads.append(path)
        return self.blobs[path]

    def positive_groups(self,spec,cells):
        # Same explicit simulated positive selection as CP93. Selected-profile
        # replay, scored metrics and references are actually measured on fixture.
        groups={(tf,m):{'scope':'OFFLINE_REHEARSAL','timeframe':tf,'method':m,
                        'status':'NO_ADMISSIBLE_PROFILE','candidates':()} for tf,m in GROUPS}
        ev={g:{} for g in GROUPS}
        tf,m,d,cfg=_profiles()[self.pid];scores={}
        for a,seg in CELLS:
            rows=cells[a,tf,seg]['rows'];w=scope('DEV')[a,tf,seg]
            r=replay(rows,w,profile_id=self.pid,detector=d,structural=cfg)
            scores[a,seg]=single(rows,r,w)|{'run_sha256':r['run_sha256']}
        ev[tf,m]={'profiles':{self.pid:{'status':'ADMISSIBLE','fixture':{'gate':'PASS'},'cells':scores,
                             'references':dev_references({k:v['metrics'] for k,v in scores.items()})}}}
        groups[tf,m].update(status='DIAGNOSTIC_PROPOSAL',candidates=(self.pid,))
        return compose_all(groups),groups,ev

    def execute(self,reader=None):
        with patch('dev_selection_candidate._groups',side_effect=self.positive_groups):
            return execute_synthetic_candidate(self.s,self.raw,self.owner_pin,10,self.run,
                manifest=self.manifest,identity=self.identity,read_blob=reader or self.read,
                authority=self.authority('analytic_claim'),writer=self.port('output_publish'),cap=self.cap)

    def finalize(self,dispatch,**overrides):
        opts=dict(reader=self.port('output_verify'),authority=self.authority('analytic_finalize'),
                  control_reader=self.independent_control,cap=self.cap,signer=self.sk.sign,public=self.public,
                  anchor=self.anchor,expected_head='a'*40)|overrides
        return finalize_synthetic_candidate(self.s,dispatch,**opts)

    def review(self,dispatch,terminal,**overrides):
        opts=dict(reader=self.port('output_verify'),writer=self.port('output_publish'),control_reader=self.independent_control,
                  anchor=self.anchor,public=self.public,manifest=self.manifest,identity=self.identity,
                  read_blob=self.read,cap=self.cap)|overrides
        return review_synthetic_candidate(self.s,dispatch,terminal,**opts)

    def test_positive_composition_and_separate_roles(self):
        d=self.execute();self.assertEqual(len(self.reads),64);self.assertEqual(self.control()['status'],'CLAIMED')
        self.assertNotIn('result',d)
        t=self.finalize(d);self.assertEqual(self.control()['status'],'COMPLETE')
        self.assertEqual(self.anchor.calls,1)
        r=self.review(d,t);self.assertEqual(r['status'],'PENDING_HUMAN_REVIEW')
        self.assertEqual(len(self.reads),128)
        v=self.port('output_verify').verify(self.s,'REVIEW',r['result_sha256'],r['package_sha256'],self.cap,prior=t['verified'])
        packet=self.port('output_delivery').delivery(self.s,v,self.cap)
        self.assertEqual(len(packet['panels']),4);self.assertNotIn('records',packet)
        lines=packet['answer_template'].splitlines()
        csv=lines[0]+'\n'+'\n'.join(x.split(';')[0]+';YES;NO;NO;YES;INDETERMINATE;YES;NO;' for x in lines[1:])+'\n'
        a=submit_synthetic_answers(self.s,self.identity,v,packet,csv,writer=self.port('output_answer'),cap=self.cap)
        self.assertEqual(a['status'],'REVIEW_CAPTURED_PENDING_ADJUDICATION')
        self.port('output_verify').verify(self.s,'ANSWERS',r['result_sha256'],a['package_sha256'],self.cap,prior=v,review_packet=packet)
        with self.assertRaises(CandidateError):submit_synthetic_answers(self.s,self.identity,v,packet,csv,
                   writer=self.port('output_answer'),cap=self.cap)
        with self.assertRaises(CandidateError):self.execute()
        self.assertEqual(len(self.reads),128)

    def test_bad_last_blob_consumes_claim_without_result(self):
        last=sorted(review_fixture.TestReviewCandidate.m['cells'],key=lambda c:(c['asset'],c['timeframe'],c['segment']))[-1]['analytical']['path']
        with self.assertRaises(CandidateError):self.execute(lambda p:self.read(p)+(b'x' if p==last else b''))
        self.assertEqual(len(self.reads),64);self.assertEqual(self.control()['status'],'CLAIMED')
        self.assertEqual(self.out.calls,[])
        with self.assertRaises(CandidateError):self.execute()

    def test_invalid_signature_or_anchor_before_complete(self):
        d=self.execute()
        with self.assertRaises(CandidateError):self.finalize(d,signer=lambda b:b'x'*64)
        with self.assertRaises(CandidateError):self.finalize(d,expected_head='b'*40)
        self.assertEqual(self.control()['status'],'CLAIMED')
        self.assertEqual(self.anchor.calls,0)

    def test_anchor_failure_after_complete_retains_terminal(self):
        d=self.execute()
        def fail(old,raw,*,force):raise CandidateError('simulated CAS conflict')
        self.anchor.publish=fail
        with self.assertRaises(CandidateError):self.finalize(d)
        self.assertEqual(self.control()['status'],'COMPLETE')
        self.assertEqual(self.anchor.current,'a'*40)
        with self.assertRaises(CandidateError):self.finalize(d)
        self.assertEqual(len(self.reads),64)

    def test_review_denies_modified_terminal_and_scope_before_reads(self):
        d=self.execute();t=self.finalize(d)
        with self.assertRaises(CandidateError):self.review(d,t|{'pin':'9'*64})
        with self.assertRaises(CandidateError):self.review(d,t,control_reader=lambda:self.control()|{'run_id':999})
        self.assertEqual(len(self.reads),64)

    def test_signed_receipt_rejects_rehash(self):
        d=self.execute();t=self.finalize(d);raw=self.anchor.read(t['commit']);record=json.loads(raw)
        altered=copy.deepcopy(record);altered['body']['status']='APPROVED'
        b=canonical(altered)
        with self.assertRaises(CandidateError):verify_signed_receipt(b,sha(b),altered['body'],self.public)

    def test_formal_entry_denied(self):
        for f in (formal_entry,_real_cells_from_supplied_bytes,_real_selection_candidate,_real_review_candidate):
            with self.assertRaises(CandidateError):f(*([None]*{formal_entry:0,_real_cells_from_supplied_bytes:6,
                                         _real_selection_candidate:5,_real_review_candidate:6}[f]))
        self.assertIsNone(self.control());self.assertFalse(self.out.calls)

    def test_formal_admission_denied_before_any_port(self):
        # Fictional metadata only, no real Approval or Freeze. Explicit
        # identity and scope contraproofs; no real metadata bytes read here.
        s=self.s|{'mode':'REAL_DEV_ANALYTICAL_CANDIDATE','purpose':'FORMAL_DEV_ANALYSIS',
                  'dataset_manifest':MANIFEST,'adjudication':DECISION,'freeze_sha':'6'*64}
        identity={k:s[k] for k in ('runner_sha','code_sha','config_sha','dependencies_sha')}
        args=dict(identity=identity,freeze=b'{}',freeze_pin=s['freeze_sha'],decision=b'',receipt=b'',provenance=b'')
        with self.assertRaises(CandidateError):authorize_formal_plan(s,b'',self.owner_pin,10,{},**args)
        with self.assertRaises(CandidateError):authorize_formal_plan(s,b'',self.owner_pin,10,{},**(args|{'identity':identity|{'runner_sha':'9'*40}}))
        self.assertIsNone(self.control());self.assertFalse(self.out.calls)


if __name__=='__main__':unittest.main()
