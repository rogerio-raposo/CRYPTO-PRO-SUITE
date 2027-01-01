import base64
import unittest
import tempfile
import ssl
import re
import json
import sys
from types import SimpleNamespace
from test_dev_formal_ports_candidate import DB,Cursor
from dev_formal_ports_candidate import CLAIM,IDENTITY
from unittest.mock import patch
from pathlib import Path
from dev_runtime_candidate import canonical,sha,CandidateError
import dev_technical_hosted_runner_candidate as runner
import dev_hosted_validation_candidate as h
import test_dev_hosted_validation_candidate as fixture

class HostedWrapperTests(unittest.TestCase):
    def test_prepare_pinned_records_and_jobs_without_role_secrets(self):
        t=fixture.HostedValidationTests();t.setUp();self.addCleanup(t.doCleanups)
        seed={'kind':'ARTIFICIAL_TECHNICAL_SEED_ATTESTATION','owner_pin':t.pin,'control':t.c,'output':t.o,
              'bindings':{},'ca_path':runner.CA_PATH,'ca_pin':'1'*64}
        raw=canonical(seed);sp=sha(raw)
        root=Path(__file__).resolve().parents[5]
        env={'GITHUB_REPOSITORY':h.REPO,'GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_RUN_ATTEMPT':'1',
             'GITHUB_JOB':'admit','GITHUB_ACTOR':h.ACTOR,'GITHUB_RUN_ID':'123','GITHUB_SHA':t.s['runner_sha'],
             'CPS_TECH_OWNER_COMMIT':'a'*40,'CPS_TECH_OWNER_PIN':t.pin,'CPS_TECH_SEED_COMMIT':'b'*40,
             'CPS_TECH_SEED_PIN':sp,'CPS_TECH_ASSEMBLY':str(root),'CPS_TECH_BUNDLE_PIN':'c'*64}
        calls=[]
        def call(method,path,data=None):
            self.assertEqual(method,'GET');calls.append(path)
            if '/actions/runs/123/attempts/1/jobs' in path:
                return {'total_count':1,'jobs':[{'name':'admit','id':1,'run_id':123,'head_sha':t.s['runner_sha'],
                    'status':'in_progress','conclusion':None}]}
            if path.endswith('/actions/runs/123'):return t.run
            for n,b in ((runner.OWNER_PATH,t.raw),(runner.SEED_PATH,raw)):
                if '/contents/'+n+'?ref=' in path:return {'type':'file','path':n,'encoding':'base64','size':len(b),'content':base64.b64encode(b).decode()}
            raise AssertionError(path)
        with patch.object(runner,'measure',return_value=t.identity),patch.object(runner.time,'time',return_value=10),patch.object(Path,'read_bytes',return_value=b'fake bundle'),patch.object(runner,'checked_ca') as ca:
            a,_,jobs=runner.prepare(env,call,'admit')
            self.assertEqual(a,t.a);self.assertEqual(len(calls),4)
            ca.assert_called_once_with(root,seed,b'fake bundle')
            with self.assertRaises(CandidateError):runner.prepare(env|{'CPS_TECH_OWNER_PIN':'d'*64},call,'admit')
            with self.assertRaises(CandidateError):runner.prepare(env|{'GITHUB_RUN_ATTEMPT':'2'},call,'admit')
    def test_checked_ca_exact_source_and_reject_drift(self):
        root=Path(__file__).resolve().parents[5]
        real=root/runner.CA_PATH; raw=real.read_bytes()
        pin=sha(raw)
        self.assertEqual(pin,'bb92c6ac31c92f4f553bffd6bf093db02c858c23e111b0b4df9bafa3fdbe00d1')
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.load_verify_locations(cafile=str(real))
        self.assertGreater(ctx.cert_store_stats()['x509_ca'],0)
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode,ssl.CERT_REQUIRED)
        manifest=canonical({'files':{runner.CA_PATH:pin}})
        seed={'ca_path':runner.CA_PATH,'ca_pin':pin}
        with tempfile.TemporaryDirectory() as tmp:
            other=Path(tmp).resolve();path=other/runner.CA_PATH
            path.parent.mkdir(parents=True);path.write_bytes(raw)
            self.assertEqual(runner.checked_ca(other,seed,manifest),path)
            for bad in (seed|{'ca_path':'/etc/ssl/certs/ca-certificates.crt'},seed|{'ca_pin':'1'*64}):
                with self.assertRaises(CandidateError):runner.checked_ca(other,bad,manifest)
            with self.assertRaises(CandidateError):runner.checked_ca(other,seed,canonical({'files':{}}))
            path.write_bytes(raw+b'\n')
            with self.assertRaises(CandidateError):runner.checked_ca(other,seed,manifest)
            path.unlink();external=other/'external.pem';external.write_bytes(raw);path.symlink_to(external)
            with self.assertRaises(CandidateError):runner.checked_ca(other,seed,manifest)

    def test_publish_impl_case_is_protected_from_plpgsql_then_terminator(self):
        # Narrow static regression of the PostgreSQL 17 read_sql_construct
        # delimiter rule (not a substitute for compiling the DDL on PostgreSQL).
        sql=Path(__file__).with_name('ANALYTICAL_DEV_OUTPUT_CANDIDATE.sql').read_text()
        marker="session_user IS DISTINCT FROM (CASE WHEN p_stage='ANSWERS' THEN a.answer_login ELSE a.publish_login END)"
        self.assertEqual(sql.count(marker),1)
        condition=sql.split('IF NOT a.active',1)[1]
        def first_top_then(text):
            depth=0
            for match in re.finditer(r"'(?:''|[^'])*'|[()]|[A-Za-z_]+",text):
                token=match.group()
                if token=='(':depth+=1
                elif token==')':depth-=1
                elif token=='THEN' and depth==0:return match.start()
            raise AssertionError('missing THEN')
        pos=first_top_then(condition)
        self.assertTrue(condition[pos:].startswith("THEN RAISE EXCEPTION 'analytical output scope rejected'"))
        old=condition.replace(marker,marker.replace('(CASE','CASE').replace('END)','END'),1)
        self.assertTrue(old[first_top_then(old):].startswith('THEN a.answer_login'))

    def test_negative_sql_requires_exact_server_denial(self):
        class SQLFail(Exception):
            sqlstate='23505'
        def fail():raise SQLFail()
        runner._expect_sql_denied(fail,'23505')
        with self.assertRaises(CandidateError):runner._expect_sql_denied(fail,'P0001')
        with self.assertRaises(CandidateError):runner._expect_sql_denied(lambda:None,'23505')
    def test_claim_diagnostics_offline(self):
        t=fixture.HostedValidationTests();t.setUp();self.addCleanup(t.doCleanups)
        root=Path(__file__).resolve().parents[5]
        b={'host':'candidate.neon.tech','login':'claim_user','database':'control_db'}
        ident=('claim_user','claim_user','control_db')
        seed={'bindings':{'analytic_claim':b},'ca_pin':sha((root/runner.CA_PATH).read_bytes())}
        secret={'host':b['host'],'user':b['login'],'database':b['database'],'password':'DO_NOT_LOG_TEST_SECRET'}
        payload={'scope_sha':h.scope_digest(t.s),'approval_sha':t.pin}
        env={'GH_TOKEN':'TEST','CPS_TECH_ASSEMBLY':str(root),'CPS_TECH_SQL_JSON':json.dumps(secret),
             'CPS_TECH_NEEDS_JSON':json.dumps({'admit':{'result':'success','outputs':{'payload':json.dumps(payload)}}})}
        jobs={'total_count':2,'jobs':[{'name':n,'id':i,'run_id':123,'run_attempt':1,'head_sha':t.s['runner_sha'],
           'status':status,'conclusion':conclusion} for n,i,status,conclusion in
           [('admit',1,'completed','success'),('claim',2,'in_progress',None)]]}
        class SQLFail(Exception):
            def __init__(self,state,message):
                super().__init__('DO_NOT_LOG_TEST_SECRET')
                self.sqlstate=state;self.diag=SimpleNamespace(message_primary=message)
        class Denied(DB):
            def __init__(self,state,message):
                super().__init__(ident,[]);self.error=SQLFail(state,message)
            def cursor(self):
                db=self
                class C(Cursor):
                    def execute(self,q,args=None):
                        if q==CLAIM:raise db.error
                        super().execute(q,args)
                return C(self)
        def wrong():return Denied('P0001','analytical claim rejected')
        def positive():return DB(ident,[(t.a['claim_head'],)])
        def duplicate():return Denied('23505','duplicate')
        def run(connections,changes=None,impl='binary',expected=None,seed_changes=None):
            calls=[];remaining=iter(connections)
            def connect(**kw):
                self.assertEqual(kw['sslmode'],'verify-full')
                self.assertEqual(kw['password'],secret['password'])
                item=next(remaining);calls.append(item)
                if isinstance(item,Exception):raise item
                return item
            d=runner.Diagnostic('claim')
            driver=SimpleNamespace(pq=SimpleNamespace(__impl__=impl),connect=connect)
            with patch.dict(sys.modules,{'psycopg':driver}),patch.object(runner,'github_request'),patch.object(runner,'prepare',return_value=(t.a,seed|(seed_changes or {}),jobs)):
                if expected:
                    with self.assertRaises(Exception) as ctx:runner.execute(env|(changes or {}),'claim',diagnostic=d)
                    self.assertEqual(d.failure(ctx.exception),'ARTIFICIAL TECHNICAL STAGE FAILED stage=claim '+expected)
                    self.assertNotIn('DO_NOT_LOG_TEST_SECRET',d.failure(ctx.exception))
                else:
                    self.assertEqual(runner.execute(env,'claim',diagnostic=d),{'claim_head':t.a['claim_head']})
            return calls
        def fmt(op,phase,state='NONE',negative='NONE'):
            return f'operation={op} phase={phase} sqlstate={state} negative={negative}'
        good=run([wrong(),positive(),duplicate()])
        self.assertEqual([(x.commits,x.rollbacks,x.closes) for x in good],[(0,1,1),(1,0,1),(0,1,1)])
        self.assertEqual(run([],{'CPS_TECH_SQL_JSON':'{bad'},expected=fmt('ROLE_BINDING','SQL_SECRET_JSON')),[])
        self.assertEqual(run([],{'CPS_TECH_SQL_JSON':json.dumps(secret|{'user':'wrong'})},expected=fmt('ROLE_BINDING','SQL_SECRET_IDENTITY')),[])
        self.assertEqual(run([],{'PGHOST':'forbidden'},expected=fmt('ROLE_BINDING','SQL_ENV_OVERRIDE')),[])
        self.assertEqual(run([],impl='python',expected=fmt('ROLE_BINDING','DRIVER')),[])
        self.assertEqual(run([],seed_changes={'ca_pin':'1'*64},expected=fmt('ROLE_BINDING','SQL_CA')),[])
        run([SQLFail('28P01','bad')],expected=fmt('WRONG_SCOPE_NEGATIVE','SQL_CONNECT','28P01','UNEXPECTED_REJECTION'))
        bad_tls=DB(ident,[],tls=False)
        run([bad_tls],expected=fmt('WRONG_SCOPE_NEGATIVE','SQL_TLS_EVIDENCE','NONE','UNEXPECTED_REJECTION'))
        self.assertEqual(bad_tls.calls,[])
        self.assertEqual((bad_tls.commits,bad_tls.rollbacks,bad_tls.closes),(0,1,1))
        absent=DB(ident,[]);del absent.pgconn
        run([absent],expected=fmt('WRONG_SCOPE_NEGATIVE','SQL_TLS_EVIDENCE','NONE','UNEXPECTED_REJECTION'))
        self.assertEqual(absent.calls,[])
        self.assertEqual((absent.commits,absent.rollbacks,absent.closes),(0,1,1))
        class InvalidEvidence:
            @property
            def ssl_in_use(self):raise SQLFail('P0001','analytical claim rejected')
        broken=DB(ident,[]);broken.pgconn=InvalidEvidence()
        run([broken],expected=fmt('WRONG_SCOPE_NEGATIVE','SQL_TLS_EVIDENCE','NONE','UNEXPECTED_REJECTION'))
        self.assertEqual(broken.calls,[])
        self.assertEqual((broken.commits,broken.rollbacks,broken.closes),(0,1,1))
        bad_identity=DB(('other',ident[1],ident[2]),[])
        run([bad_identity],expected=fmt('WRONG_SCOPE_NEGATIVE','SQL_SESSION_IDENTITY','NONE','UNEXPECTED_REJECTION'))
        self.assertEqual(bad_identity.calls,[(IDENTITY,None)])
        self.assertEqual((bad_identity.commits,bad_identity.rollbacks,bad_identity.closes),(0,1,1))
        run([Denied('42883','bad')],expected=fmt('WRONG_SCOPE_NEGATIVE','SQL_EXECUTE','42883','UNEXPECTED_REJECTION'))
        run([Denied('P0001','wrong')],expected=fmt('WRONG_SCOPE_NEGATIVE','SQL_EXECUTE','P0001','UNEXPECTED_REJECTION'))
        run([positive()],expected=fmt('WRONG_SCOPE_NEGATIVE','NEGATIVE_ASSERTION','NONE','NEGATIVE_ACCEPTED'))
        run([wrong(),Denied('42501','bad')],expected=fmt('PRIMARY','SQL_EXECUTE','42501'))
        run([wrong(),positive(),Denied('P0001','bad')],expected=fmt('DUPLICATE_NEGATIVE','SQL_EXECUTE','P0001','UNEXPECTED_REJECTION'))
    def test_diagnostic_vocabulary_blocks_arbitrary_values(self):
        secret='DO_NOT_LOG_TEST_SECRET'
        d=runner.Diagnostic(secret);d.start(secret,secret)
        class Error(Exception):sqlstate=secret
        self.assertEqual(d.failure(Error(secret)),'ARTIFICIAL TECHNICAL STAGE FAILED stage=UNKNOWN operation=UNKNOWN phase=UNKNOWN sqlstate=OTHER negative=NONE')

    def test_read_token_cannot_mutate_or_redirect(self):
        class Opener:
            def open(self,*args,**kwargs):raise AssertionError('must fail before request')
        c=runner.github_request('ARTIFICIAL',opener=Opener())
        for method,path in (('PATCH',runner.ROOT+'/git/refs/heads/other'),('GET','https://other.invalid'),
                            ('GET',runner.ROOT+'/../other')):
            with self.assertRaises(CandidateError):c(method,path)

if __name__=='__main__':unittest.main()
