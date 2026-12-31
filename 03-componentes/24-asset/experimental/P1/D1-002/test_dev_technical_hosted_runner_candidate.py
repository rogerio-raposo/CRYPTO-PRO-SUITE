import base64
import unittest
import tempfile
import ssl
import re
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
    def test_read_token_cannot_mutate_or_redirect(self):
        class Opener:
            def open(self,*args,**kwargs):raise AssertionError('must fail before request')
        c=runner.github_request('ARTIFICIAL',opener=Opener())
        for method,path in (('PATCH',runner.ROOT+'/git/refs/heads/other'),('GET','https://other.invalid'),
                            ('GET',runner.ROOT+'/../other')):
            with self.assertRaises(CandidateError):c(method,path)

if __name__=='__main__':unittest.main()
