"""SQLite protocol surrogate; no actual SQL ACL/Neon connections."""
import concurrent.futures
import copy
import json
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from dev_relational_output_candidate import (
    OutputSqlPort, Package, make_package, verify_readback, finalize_result,
    live_entry, sha, canonical, scope_digest, CandidateError, require, STAGES,
)
from dev_runtime_candidate import approval, SqlAuthority, claim_synthetic, MANIFEST, DECISION
from test_dev_runtime_candidate import MockPG, test_scope, grant
import test_dev_review_candidate as review_fixture


class MockOutput:
    """Atomic role/sequence/cap surrogate, not PostgreSQL or security boundary."""
    def __init__(self,path,s,cap):
        self.path,self.scope,self.cap=path,s,cap
        self.calls=[]
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE package (id TEXT,stage TEXT,sha TEXT,m BLOB,d1 BLOB,d2 BLOB,PRIMARY KEY(id,stage))')
    def __call__(self,role,query,args):
        self.calls.append((role,query))
        require(args[:2]==(self.scope['authorization_id'],scope_digest(self.scope)),'mock scope')
        id=args[0]
        with sqlite3.connect(self.path) as db:
            if role in ('output_publish','output_answer'):
                if role=='output_publish':
                    require(query=='SELECT cps_asset_output.publish_result_review(%s,%s,%s,%s,%s,%s,%s,%s)','mock query')
                    stage,result,prior,raw,d1,d2=args[2:]
                    require(stage in ('RESULT','REVIEW'),'mock publish stage')
                else:
                    require(query=='SELECT cps_asset_output.publish_answers(%s,%s,%s,%s,%s,%s)','mock query')
                    stage='ANSWERS'
                    result,prior,raw,d1=args[2:];d2=None
                db.execute('BEGIN IMMEDIATE')
                if stage=='RESULT':require(prior is None,'mock predecessor')
                else:
                    old=db.execute('SELECT sha,m FROM package WHERE id=? AND stage=?',
                        (id,'RESULT' if stage=='REVIEW' else 'REVIEW')).fetchone()
                    require(old and old[0]==prior and json.loads(old[1])['result_sha256']==result,'mock predecessor')
                used=db.execute('SELECT coalesce(sum(length(m)+length(d1)+coalesce(length(d2),0)),0) FROM package WHERE id=?',(id,)).fetchone()[0]
                require(used+len(raw)+len(d1)+len(d2 or b'')<=self.cap,'mock aggregate cap')
                pin=sha(raw)
                try:db.execute('INSERT INTO package VALUES (?,?,?,?,?,?)',(id,stage,pin,raw,d1,d2))
                except sqlite3.IntegrityError as e:raise CandidateError('mock duplicate') from e
                return pin
            if role=='output_verify':
                require(query=='SELECT * FROM cps_asset_output.read_package(%s,%s,%s)','mock query')
                return db.execute('SELECT sha,m,d1,d2 FROM package WHERE id=? AND stage=?',(id,args[2])).fetchone()
            require(role=='output_delivery' and query=='SELECT * FROM cps_asset_output.read_packet(%s,%s,%s)','mock role/query')
            row=db.execute("SELECT d2 FROM package WHERE id=? AND stage='REVIEW' AND sha=?",(id,args[2])).fetchone()
            return (sha(row[0]),row[0]) if row else None


class RelationalOutputTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t=review_fixture.TestReviewCandidate('test_measured_review_roundtrip_and_reopen')
        t.setUpClass();t.setUp()
        try:
            cls.result=t.selection();cls.binding=t.prepare(cls.result);cls.packet=t.store.reviewer_packet(t.m['identity'])
            lines=cls.packet['answer_template'].splitlines()
            csv=lines[0]+'\n'+'\n'.join(x.split(';')[0]+';YES;NO;NO;YES;INDETERMINATE;YES;NO;' for x in lines[1:])+'\n'
            cls.answers=t.store.submit(t.m['identity'],cls.binding['packet_sha256'],csv)
            cls.s=test_scope(t.pin);cls.h=cls.result['result_sha256'];cls.cap=1024*1024
        finally:t.doCleanups()

    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
        self.mock=MockOutput(self.root/'output.sqlite',self.s,self.cap)
        self.port=OutputSqlPort(self.mock)

    def result_doc(self):return {'result.json':self.result}
    def review_docs(self):return {'binding.json':self.binding,'packet.json':self.packet}

    def test_result_finalize_review_delivery_answers(self):
        raw,pin,run=grant(self.s);e=approval(raw,pin,self.s,10,run)
        auth=SqlAuthority(MockPG(self.root/'control.sqlite',e))
        e,claim=claim_synthetic(self.s,raw,pin,10,run,auth)
        p=self.port.publish(self.s,'RESULT',self.h,self.result_doc(),self.cap)
        v=finalize_result(self.s,e,claim,self.h,p,self.cap,self.port,auth)
        with self.assertRaises(CandidateError):finalize_result(self.s,e,claim,self.h,p,self.cap,self.port,auth)
        b=self.port.publish(self.s,'REVIEW',self.h,self.review_docs(),self.cap,prior=v)
        w=self.port.verify(self.s,'REVIEW',self.h,b,self.cap,prior=v)
        packet=self.port.delivery(self.s,w,self.cap)
        self.assertEqual(packet,self.packet)
        self.assertNotIn('records',packet)
        a=self.port.publish(self.s,'ANSWERS',self.h,{'answers.json':self.answers},self.cap,prior=w,review_packet=self.packet)
        self.assertEqual(self.port.verify(self.s,'ANSWERS',self.h,a,self.cap,prior=w,review_packet=self.packet)['result_sha256'],self.h)
        with self.assertRaises(CandidateError):self.port.publish(self.s,'ANSWERS',self.h,{'answers.json':self.answers},self.cap,prior=w,review_packet=self.packet)
        self.assertTrue({'output_publish','output_verify','output_delivery','output_answer'}<=set(x[0] for x in self.mock.calls))

    def test_no_overwrite_concurrent(self):
        def write(_):
            try:return self.port.publish(self.s,'RESULT',self.h,self.result_doc(),self.cap)
            except CandidateError:return None
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex: wins=list(ex.map(write,range(2)))
        self.assertEqual(sum(v is not None for v in wins),1)

    def test_bad_inputs_fail_before_transport(self):
        for f in (lambda:self.port.publish(self.s,'RESULT',self.h,self.result_doc(),1),
                  lambda:self.port.publish(self.s,'REVIEW',self.h,self.review_docs(),self.cap),
                  lambda:self.port.publish(self.s,'RESULT',self.h,{'wrong.json':self.result},self.cap),
                  lambda:self.port.delivery(self.s,{'stage':'RESULT'},self.cap),
                  lambda:live_entry(),
                  lambda:self.port.publish(self.s|{'phase':'VAL'},'RESULT',self.h,self.result_doc(),self.cap),
                  lambda:self.port.publish(self.s|{'mode':'REAL_DEV_ANALYTICAL_CANDIDATE','purpose':'FORMAL_DEV_ANALYSIS',
                    'dataset_manifest':MANIFEST,'adjudication':DECISION,'freeze_sha':'6'*64},'RESULT',self.h,self.result_doc(),self.cap)):
            with self.assertRaises(CandidateError):f()
        self.assertEqual(self.mock.calls,[])

    def test_mutation_before_finalize_denied(self):
        raw,pin,run=grant(self.s);e=approval(raw,pin,self.s,10,run)
        auth=SqlAuthority(MockPG(self.root/'control.sqlite',e))
        e,claim=claim_synthetic(self.s,raw,pin,10,run,auth)
        p=self.port.publish(self.s,'RESULT',self.h,self.result_doc(),self.cap)
        with sqlite3.connect(self.mock.path) as db:db.execute("UPDATE package SET d1=? WHERE stage='RESULT'",(b'{}',))
        with self.assertRaises(CandidateError):finalize_result(self.s,e,claim,self.h,p,self.cap,self.port,auth)
        with sqlite3.connect(self.root/'control.sqlite') as db:self.assertIsNone(db.execute('SELECT terminal FROM claim').fetchone()[0])

    def test_aggregate_cap_atomic_and_predecessor(self):
        p1=make_package(self.s,'RESULT',self.h,self.result_doc(),self.cap)
        small=len(p1.manifest)+len(p1.doc1)+100
        mock=MockOutput(self.root/'small.sqlite',self.s,small);port=OutputSqlPort(mock)
        pin=port.publish(self.s,'RESULT',self.h,self.result_doc(),self.cap);v=port.verify(self.s,'RESULT',self.h,pin,self.cap)
        with self.assertRaises(CandidateError):port.publish(self.s,'REVIEW',self.h,self.review_docs(),self.cap,prior=v|{'package_sha256':'7'*64})
        with self.assertRaises(CandidateError):port.publish(self.s,'REVIEW',self.h,self.review_docs(),self.cap,prior=v)
        with sqlite3.connect(mock.path) as db:self.assertEqual(db.execute('SELECT stage FROM package').fetchall(),[('RESULT',)])

    def test_unblinded_packet_and_rehashed_answer_denied(self):
        pin=self.port.publish(self.s,'RESULT',self.h,self.result_doc(),self.cap)
        v=self.port.verify(self.s,'RESULT',self.h,pin,self.cap)
        packet=self.packet|{'records':self.binding['records']}
        binding=self.binding|{'packet_sha256':sha(canonical(packet))}
        binding['binding_sha256']=sha(canonical({k:v for k,v in binding.items() if k!='binding_sha256'}))
        with self.assertRaises(CandidateError):self.port.publish(self.s,'REVIEW',self.h,
            {'binding.json':binding,'packet.json':packet},self.cap,prior=v)
        nested=copy.deepcopy(self.packet)
        nested['panels'][0]['panels'][0]['swings'][0]['profile_id']='detector-private'
        binding=self.binding|{'packet_sha256':sha(canonical(nested))}
        binding['binding_sha256']=sha(canonical({k:v for k,v in binding.items() if k!='binding_sha256'}))
        with self.assertRaises(CandidateError):self.port.publish(self.s,'REVIEW',self.h,
            {'binding.json':binding,'packet.json':nested},self.cap,prior=v)
        b=self.port.publish(self.s,'REVIEW',self.h,self.review_docs(),self.cap,prior=v)
        w=self.port.verify(self.s,'REVIEW',self.h,b,self.cap,prior=v)
        altered=self.answers|{'answers':{}}
        altered['receipt_sha256']=sha(canonical({k:v for k,v in altered.items() if k!='receipt_sha256'}))
        with self.assertRaises(CandidateError):self.port.publish(self.s,'ANSWERS',self.h,
            {'answers.json':altered},self.cap,prior=w,review_packet=self.packet)
        with self.assertRaises(CandidateError):self.port.delivery(self.s,w|{'review_status':'HOLD_NO_ELIGIBLE_CASE'},self.cap)

    def test_noncanonical_and_packet_tamper(self):
        p=make_package(self.s,'RESULT',self.h,self.result_doc(),self.cap)
        with self.assertRaises(CandidateError):verify_readback(self.s,'RESULT',self.h,p.pin,replace(p,doc1=p.doc1+b' '),self.cap)
        pin=self.port.publish(self.s,'RESULT',self.h,self.result_doc(),self.cap);v=self.port.verify(self.s,'RESULT',self.h,pin,self.cap)
        b=self.port.publish(self.s,'REVIEW',self.h,self.review_docs(),self.cap,prior=v);w=self.port.verify(self.s,'REVIEW',self.h,b,self.cap,prior=v)
        with self.assertRaises(CandidateError):self.port.delivery(self.s,w|{'packet_sha256':'9'*64},self.cap)
        with self.assertRaises(CandidateError):self.port.publish(self.s,'ANSWERS',self.h,{'answers.json':self.answers},self.cap,prior=w|{'binding_sha256':'9'*64},review_packet=self.packet)


if __name__=='__main__':unittest.main()
