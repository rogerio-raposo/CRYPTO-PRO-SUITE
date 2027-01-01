"""Formal-shaped protocol negatives, all injected test data; no database/network."""
import unittest
from types import SimpleNamespace
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from dev_formal_ports_candidate import (
    Binding,FixedRoleSql,IDENTITY,CLAIM,COMPLETE,VERIFY,PUBLISH,activation_candidate,
    ControlPortCandidate,FormalOutputCandidate,claim_pin,
)
from dev_runtime_candidate import MANIFEST,DECISION,scope_digest,sha,canonical,CandidateError,EXPERIMENT
from dev_formal_flow_candidate import receipt_body
from dev_relational_output_candidate import make_package
from test_dev_runtime_candidate import test_scope

class Cursor:
    def __init__(self,db):self.db=db;self.rows=[]
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def execute(self,q,args=None):
        self.db.calls.append((q,args))
        self.rows=list(self.db.identity if q==IDENTITY else [] if q=='SET TRANSACTION READ ONLY' else self.db.rows)
    def fetchone(self):return self.rows.pop(0) if self.rows else None

class DB:
    def __init__(self,identity,rows,autocommit=False,*,tls=True):
        self.pgconn=SimpleNamespace(ssl_in_use=tls)
        self.identity=[identity];self.rows=rows;self.autocommit=autocommit
        self.calls=[];self.commits=self.rollbacks=self.closes=0
    def cursor(self):return Cursor(self)
    def commit(self):self.commits+=1
    def rollback(self):self.rollbacks+=1
    def close(self):self.closes+=1

class FormalPortsTests(unittest.TestCase):
    def setUp(self):
        self.s=test_scope('1'*64)|{'mode':'REAL_DEV_ANALYTICAL_CANDIDATE','purpose':'FORMAL_DEV_ANALYSIS',
                                    'dataset_manifest':MANIFEST,'adjudication':DECISION,'freeze_sha':'2'*64}
        self.e={'scope_sha':scope_digest(self.s),'approval_sha':'3'*64,'authorization_id':self.s['authorization_id'],
                'run_id':100,'attempt':1}
        self.sk=Ed25519PrivateKey.generate()
        self.plan={'evidence':self.e,'formal_execution_enabled':False,'max_total_bytes':100000,
                   'signer_public':self.sk.public_key().public_bytes_raw().hex(),'input_objects':64,
                   'input_stored_bytes':3082322,'manifest_sha256':MANIFEST,'adjudication':DECISION}
        common={'authorization_id':self.s['authorization_id'],'scope_sha':scope_digest(self.s)}
        self.c=common|{'approval_sha':self.e['approval_sha'],'freeze_sha':self.s['freeze_sha'],
                       'runner_sha':self.s['runner_sha'],'status':'AUTHORIZED_UNCLAIMED'}
        self.o=common|{'purpose':'FORMAL_DEV_ANALYSIS','active':True,'max_total_bytes':100000}
        self.a=activation_candidate(self.s,self.plan,self.c,self.o)
        self.state=self.e|{'claim_head':self.a['claim_head'],'status':'CLAIMED','package_sha256':None}
        result={'experiment':EXPERIMENT,'phase':'DEV','mode':self.s['mode'],'manifest_sha256':MANIFEST,
                'identity':self.s['authorization_id'],'formal_execution_authorized':False,'candidate_lock':None}
        result['admission']={'scope_sha':scope_digest(self.s),'approval_sha':self.e['approval_sha'],
                             'authorization_id':self.e['authorization_id'],'run_id':self.e['run_id'],
                             'claim_head':self.a['claim_head'],'input_sha256':'7'*64}
        self.h=sha(canonical(result));result['result_sha256']=self.h
        self.docs={'result.json':result};self.rows={};self.calls=[]

    def transport(self,role,sql,args):
        self.calls.append((role,sql))
        if role=='output_publish':
            aid,scope,stage,h,prior,m,d1,d2=args
            if stage in self.rows:raise CandidateError('duplicate')
            self.rows[stage]=(sha(m),m,d1,d2)
            return sha(m)
        if role=='output_verify':return self.rows[args[2]]
        if role=='analytic_claim':return claim_pin(self.s,self.e)
        if role=='analytic_finalize':return args[-1]
        raise AssertionError(role)

    def test_activation_and_control(self):
        self.assertEqual(ControlPortCandidate(self.a,self.transport).claim(),self.a['claim_head'])
        for c,o,p in ((self.c|{'approval_sha':'9'*64},self.o,self.plan),
                      (self.c,self.o|{'active':False},self.plan),
                      (self.c,self.o|{'max_total_bytes':999},self.plan),
                      (self.c,self.o,self.plan|{'formal_execution_enabled':True})):
            with self.assertRaises(CandidateError):activation_candidate(self.s,p,c,o)

    def test_formal_result_readback_and_terminal(self):
        p=FormalOutputCandidate(self.a,self.transport)
        pin=p.publish('RESULT',self.h,self.docs,self.state)
        v,docs=p.verify_documents('RESULT',self.h,pin,self.state)
        self.assertEqual(docs,self.docs)
        with self.assertRaises(CandidateError):make_package(self.s,'RESULT',self.h,self.docs,100000)
        with self.assertRaises(CandidateError):p.publish('RESULT',self.h,self.docs,self.state)
        d={'evidence':self.e,'claim_head':self.a['claim_head'],'result_sha256':self.h,
           'package_sha256':pin,'input_sha256':'7'*64}
        control=ControlPortCandidate(self.a,self.transport)
        self.assertEqual(control.complete(v,d),pin)
        b=receipt_body(self.s,d,v);raw=canonical({'body':b,'signature':self.sk.sign(canonical(b)).hex()})
        terminal={'dispatch':d,'verified':v,'raw':raw,'pin':sha(raw)}
        done=self.state|{'status':'COMPLETE','package_sha256':pin}
        self.assertEqual(p.verify('RESULT',self.h,pin,done,terminal=terminal),v)
        for state,t in ((done,terminal|{'pin':'9'*64}), (done|{'package_sha256':'9'*64},terminal), (self.state,terminal)):
            with self.assertRaises(CandidateError):p.verify('RESULT',self.h,pin,state,terminal=t)

    def test_claim_and_stage_fail_before_transport(self):
        p=FormalOutputCandidate(self.a,self.transport)
        for state in (self.state|{'claim_head':'9'*64}, self.state|{'status':'COMPLETE'}, self.state|{'run_id':101}):
            with self.assertRaises(CandidateError):p.publish('RESULT',self.h,self.docs,state)
        with self.assertRaises(CandidateError):p.publish('REVIEW',self.h,{},self.state)
        self.assertEqual(self.calls,[])

    def test_exact_role_and_session(self):
        b=Binding('analytic_claim','claim_user','control_db')
        db=DB(('claim_user','claim_user','control_db'),[('a'*64,)])
        calls=[]
        port=FixedRoleSql(b,lambda:(calls.append(1),db)[1])
        with self.assertRaises(CandidateError):port('analytic_finalize',COMPLETE,(1,)*7)
        with self.assertRaises(CandidateError):port('analytic_claim',CLAIM+';DROP TABLE x',(1,)*5)
        self.assertEqual(calls,[])
        self.assertEqual(port('analytic_claim',CLAIM,(1,)*5),'a'*64)
        self.assertEqual((db.commits,db.rollbacks,db.closes),(1,0,1))
        for identity in (('other','other','control_db'),('claim_user','other','control_db'),
                         ('claim_user','claim_user','wrong'),('claim_user','claim_user','control_db','extra')):
            db=DB(identity,[('a'*64,)])
            with self.assertRaises(CandidateError):port('analytic_claim',CLAIM,(1,)*5)
            self.assertEqual(db.calls,[(IDENTITY,None)])
            self.assertEqual((db.commits,db.rollbacks,db.closes),(0,1,1))

    def test_client_tls_fail_closed_before_any_cursor_sql(self):
        b=Binding('analytic_claim','claim_user','control_db')
        identity=(b.login,b.login,b.database)
        class ErrorPgconn:
            @property
            def ssl_in_use(self):raise RuntimeError('ARTIFICIAL secret-bearing driver error')
        for label,value in [('false',False),('none',None),('int',1),('str','True'),
                            ('missing_attribute',SimpleNamespace()),('getter_error',ErrorPgconn())]:
            with self.subTest(label=label):
                db=DB(identity,[('a'*64,)],tls=value)
                if label in ('missing_attribute','getter_error'):db.pgconn=value
                mark=[]
                with self.assertRaises(CandidateError) as ctx:FixedRoleSql(b,lambda:db,observe=mark.append)(b.role,CLAIM,(1,)*5)
                self.assertNotIn('ARTIFICIAL',str(ctx.exception))
                self.assertEqual(mark[-1],'SQL_TLS_EVIDENCE')
                self.assertEqual(db.calls,[])
                self.assertEqual((db.commits,db.rollbacks,db.closes),(0,1,1))
        db=DB(identity,[]);del db.pgconn
        with self.assertRaises(CandidateError):FixedRoleSql(b,lambda:db)(b.role,CLAIM,(1,)*5)
        self.assertEqual(db.calls,[])
        self.assertEqual((db.commits,db.rollbacks,db.closes),(0,1,1))
        # Each connection is checked independently: one success never admits
        # a subsequent connection without evidence.
        ok=DB(identity,[('a'*64,)]);bad=DB(identity,[('a'*64,)],tls=False)
        seq=iter((ok,bad));port=FixedRoleSql(b,lambda:next(seq))
        self.assertEqual(port(b.role,CLAIM,(1,)*5),'a'*64)
        with self.assertRaises(CandidateError):port(b.role,CLAIM,(1,)*5)
        self.assertEqual(bad.calls,[])
        self.assertEqual((bad.commits,bad.rollbacks,bad.closes),(0,1,1))
        self.assertNotIn('pg_stat_ssl',IDENTITY)

    def test_read_only_and_multiple_rows(self):
        b=Binding('output_verify','verify_user','dev_db')
        db=DB(('verify_user','verify_user','dev_db'),[('a',b'b',b'c',None)])
        p=FixedRoleSql(b,lambda:db)
        self.assertEqual(p('output_verify',VERIFY,(1,2,3)),('a',b'b',b'c',None))
        self.assertEqual(db.calls[0],('SET TRANSACTION READ ONLY',None))
        self.assertEqual((db.commits,db.rollbacks,db.closes),(0,1,1))
        db=DB(('verify_user','verify_user','dev_db'),[('a',b'b',b'c',None)]*2)
        with self.assertRaises(CandidateError):p('output_verify',VERIFY,(1,2,3))
        self.assertEqual((db.commits,db.rollbacks,db.closes),(0,1,1))

if __name__=='__main__':unittest.main()
