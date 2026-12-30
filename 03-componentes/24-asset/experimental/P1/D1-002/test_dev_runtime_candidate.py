import concurrent.futures
import copy
import json
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from dev_runtime_candidate import *
import test_dev_review_candidate as review_fixture


class MockAWS:
    """No network. Mirrors the fixed CLI port shape and conditional write."""
    def __init__(self):
        self.objects={};self.calls=[];self.bad_range=False

    def __call__(self, mode, argv):
        self.calls.append((mode,tuple(argv)))
        key=argv[argv.index('--key')+1]
        assert argv[argv.index('--bucket')+1]==BUCKET
        if argv[1]=='put-object':
            assert mode=='RW' and argv[argv.index('--if-none-match')+1]=='*'
            if key in self.objects:
                raise CandidateError('already exists')
            self.objects[key]=Path(argv[argv.index('--body')+1]).read_bytes()
            return b'{}'
        assert argv[1]=='get-object' and mode=='RO'
        n=int(argv[argv.index('--range')+1].split('-')[1])+1
        body=self.objects[key]
        Path(argv[-3]).write_bytes(body[:n])
        return canonical({'ContentLength':n,'ContentRange':f'bytes 0-{n-1}/{len(body)}'
                          if not self.bad_range else 'invalid'})


class MockPG:
    """SQLite transactional protocol rehearsal only; not PostgreSQL validation."""
    def __init__(self,path,evidence):
        self.path=path;self.e=evidence
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE claim(id TEXT PRIMARY KEY,run INTEGER,head TEXT,terminal TEXT)')
    def __call__(self,role,query):
        m=re.fullmatch(r'SELECT cps_asset_analytics\.(claim|complete)\((.*)\);',query)
        assert m
        action,args=m.group(1),m.group(2).split(',')
        a,s,p,run,attempt=(x.strip("'") for x in args[:5])
        require((a,s,p)==tuple(self.e[x] for x in ('authorization_id','scope_sha','approval_sha'))
                and attempt=='1','mock seed mismatch')
        if action=='claim':
            assert role=='analytic_claim'
            h=sha(f'{a}|{s}|{p}|{run}|{attempt}'.encode())
            try:
                with sqlite3.connect(self.path) as db:
                    db.execute('INSERT INTO claim VALUES (?,?,?,NULL)',(a,int(run),h))
            except sqlite3.IntegrityError as exc:
                raise CandidateError('mock duplicate logical claim') from exc
            return h
        assert role=='analytic_finalize'
        h,package=(x.strip("'") for x in args[5:])
        with sqlite3.connect(self.path) as db:
            require(db.execute('UPDATE claim SET terminal=? WHERE id=? AND run=? AND head=? AND terminal IS NULL',
                     (package,a,int(run),h)).rowcount==1,'mock completion denied')
        return package


def test_scope(manifest=None):
    return {'experiment':EXPERIMENT,'phase':'DEV','mode':'SYNTHETIC_ONLY',
            'purpose':'SYNTHETIC_ANALYTICAL_REHEARSAL','authorization_id':'1'*32,
            'dataset_manifest':manifest or sha(b'fixture manifest'),'adjudication':sha(b'fixture adjudication'),
            'runner_sha':'2'*40,'code_sha':'3'*64,'config_sha':'4'*64,'dependencies_sha':'5'*64,
            'freeze_sha':None}


def grant(s,run=12):
    rec={'kind':'SYNTHETIC_TEST_RECORD','decision':s['purpose'],'decision_reference':'TEST ONLY',
         'scope':s,'issued_at':1,'expires_at':100}
    raw=canonical(rec)
    r={'id':run,'attempt':1,'head_sha':s['runner_sha'],'event':'workflow_dispatch',
       'repository':'rogerio-raposo/CRYPTO-PRO-SUITE','actor':'rogerio-raposo'}
    return raw,sha(raw),r


class RuntimeTest(unittest.TestCase):
    def test_approval_scope_and_denial(self):
        s=test_scope();raw,pin,r=grant(s)
        e=approval(raw,pin,s,10,r)
        self.assertEqual(e['scope_sha'],scope_digest(s))
        for invalid in [r|{'attempt':2},r|{'head_sha':'9'*40},r|{'actor':'other'}]:
            with self.assertRaises(CandidateError):approval(raw,pin,s,10,invalid)
        for invalid in [s|{'phase':'VAL'},s|{'phase':'HOLDOUT'},s|{'dataset_manifest':MANIFEST},
                        s|{'purpose':'FORMAL_DEV_ANALYSIS'},s|{'freeze_sha':'6'*64}]:
            with self.assertRaises(CandidateError):approval(raw,pin,invalid,10,r)
        with self.assertRaises(CandidateError):approval(raw,pin,s,100,r)
        with self.assertRaises(CandidateError):approval(raw,'9'*64,s,10,r)
        real=s|{'mode':'REAL_DEV_ANALYTICAL_CANDIDATE','purpose':'FORMAL_DEV_ANALYSIS',
                'dataset_manifest':MANIFEST,'adjudication':DECISION}
        with self.assertRaises(CandidateError):check_scope(real)
        real['freeze_sha']='6'*64
        with self.assertRaises(CandidateError):approval(raw,pin,real,10,r)

    def test_single_claim_across_dispatches_and_terminal(self):
        s=test_scope();raw,pin,r=grant(s)
        a=approval(raw,pin,s,10,r);b=approval(raw,pin,s,10,r|{'id':13})
        with tempfile.TemporaryDirectory() as d:
            pg=MockPG(Path(d)/'mock.sqlite',a);auth=SqlAuthority(pg)
            def try_claim(e):
                try:return e,auth.claim(e)
                except CandidateError:return e,None
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                res=list(pool.map(try_claim,[a,b]))
            winners=[(e,h) for e,h in res if h is not None]
            self.assertEqual(len(winners),1)
            e,h=winners[0];other=b if e==a else a
            with self.assertRaises(CandidateError):auth.complete(other,h,'6'*64)
            self.assertEqual(auth.complete(e,h,'6'*64),'6'*64)
            with self.assertRaises(CandidateError):auth.claim(e)
            with self.assertRaises(CandidateError):auth.complete(e,h,'6'*64)

    def test_exact_s3_scope_and_no_fallback(self):
        aws=MockAWS();key='synthetic-only/test.json'
        w=ScopedS3(aws,'RW',{key:1024});r=ScopedS3(aws,'RO',{key:1024})
        body=b'artificial'
        w.put_once(key,body)
        self.assertEqual(r.get(key,len(body),sha(body)),body)
        with self.assertRaises(CandidateError):w.put_once(key,body)
        calls=len(aws.calls)
        for fn in (lambda:r.get('other',1,sha(b'x')),lambda:w.put_once('other',b'x'),
                   lambda:r.put_once(key,b'x'),lambda:w.get(key,len(body),sha(body))):
            with self.assertRaises(CandidateError):fn()
        self.assertEqual(len(aws.calls),calls)
        aws.bad_range=True
        with self.assertRaises(CandidateError):r.get(key,len(body),sha(body))
        aws.bad_range=False
        with self.assertRaises(CandidateError):r.get(key,len(body),'7'*64)

    def test_integrated_review_packages(self):
        # Reuse the actual synthetic CP93 replay/review fixture. Only the
        # selection decision is simulated, never a formal permission.
        t=review_fixture.TestReviewCandidate('test_measured_review_roundtrip_and_reopen')
        t.setUpClass();t.setUp()
        try:
            result=t.selection();binding=t.prepare(result)
            packet=t.store.reviewer_packet(t.m['identity'])
            lines=packet['answer_template'].splitlines()
            csv=lines[0]+'\n'+'\n'.join(x.split(';')[0]+';YES;NO;NO;YES;INDETERMINATE;YES;NO;' for x in lines[1:])+'\n'
            answers=t.store.submit(t.m['identity'],binding['packet_sha256'],csv)
            s=test_scope(t.pin);h=result['result_sha256'];aws=MockAWS()
            raw,pin,run=grant(s)
            evidence=approval(raw,pin,s,10,run)
            tmp=tempfile.TemporaryDirectory();t.addCleanup(tmp.cleanup)
            authority=SqlAuthority(MockPG(Path(tmp.name)/'runtime.sqlite',evidence))
            evidence,claim=claim_synthetic(s,raw,pin,10,run,authority)
            d1=publish_package(s,'RESULT',h,{'result.json':result},aws)
            k=package_prefix(s,'RESULT')+'result.json'
            original=aws.objects[k];aws.objects[k]=b'X'+original[1:]
            with self.assertRaises(CandidateError):
                finalize_verified_result(s,evidence,claim,d1,aws,authority)
            aws.objects[k]=original
            v1=finalize_verified_result(s,evidence,claim,d1,aws,authority)
            with self.assertRaises(CandidateError):
                finalize_verified_result(s,evidence,claim,d1,aws,authority)
            with self.assertRaises(CandidateError):publish_package(s,'REVIEW',h,{'binding.json':binding,'packet.json':packet},aws)
            d2=publish_package(s,'REVIEW',h,{'binding.json':binding,'packet.json':packet},aws,prior=v1)
            v2=verify_package(s,'REVIEW',d2,aws,prior=v1)
            d3=publish_package(s,'ANSWERS',h,{'answers.json':answers},aws,prior=v2)
            v3=verify_package(s,'ANSWERS',d3,aws,prior=v2)
            self.assertEqual(v3['result_sha256'],h)
            self.assertEqual(len(aws.objects),7)
            self.assertTrue(all(k.startswith(OUTPUT+'synthetic-only/') for k in aws.objects))
            self.assertTrue(all((m=='RW')==(a[1]=='put-object') for m,a in aws.calls))
            with self.assertRaises(CandidateError):publish_package(s,'RESULT',h,{'result.json':result},aws)
            with self.assertRaises(CandidateError):verify_package(s,'ANSWERS',d3,aws,prior=v1)
            k=package_prefix(s,'REVIEW')+'packet.json'
            aws.objects[k]=b'X'+aws.objects[k][1:]
            with self.assertRaises(CandidateError):verify_package(s,'REVIEW',d2,aws,prior=v1)
        finally:
            t.doCleanups()

    def test_real_entry_disabled(self):
        aws=MockAWS()
        with self.assertRaises(CandidateError):live_entry(aws)
        self.assertFalse(aws.calls)
        with self.assertRaises(CandidateError):real_input_inventory(b'{}')
        s=test_scope()|{'mode':'REAL_DEV_ANALYTICAL_CANDIDATE','purpose':'READONLY_BYTES_PREFLIGHT',
                        'dataset_manifest':MANIFEST,'adjudication':DECISION}
        check_scope(s)
        with self.assertRaises(CandidateError):package_prefix(s,'RESULT')
        with self.assertRaises(CandidateError):publish_package(s,'RESULT','1'*64,{},aws)
        self.assertFalse(aws.calls)


if __name__=='__main__':
    unittest.main()
