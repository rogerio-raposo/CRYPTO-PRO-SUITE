import base64
import unittest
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
              'bindings':{},'ca_path':'/artificial','ca_pin':'1'*64}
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
        with patch.object(runner,'measure',return_value=t.identity),patch.object(runner.time,'time',return_value=10),patch.object(Path,'read_bytes',return_value=b'fake bundle'):
            a,_,jobs=runner.prepare(env,call,'admit')
            self.assertEqual(a,t.a);self.assertEqual(len(calls),4)
            with self.assertRaises(CandidateError):runner.prepare(env|{'CPS_TECH_OWNER_PIN':'d'*64},call,'admit')
            with self.assertRaises(CandidateError):runner.prepare(env|{'GITHUB_RUN_ATTEMPT':'2'},call,'admit')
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
