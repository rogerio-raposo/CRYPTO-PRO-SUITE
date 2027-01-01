"""Artificial host/connector bindings; no external request or secret."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dev_runtime_candidate import CandidateError,canonical,sha,scope_digest
import dev_formal_hosted_binding_candidate as h
from dev_private_review_connector_candidate import ReviewConnectorCandidate,ROLES,PROJECT,BRANCH,DB,CHUNK
from dev_formal_ports_candidate import DELIVER,ANSWER,VERIFY,ROLE_SQL
import test_dev_formal_ports_candidate as fixtures

class HostTests(unittest.TestCase):
    def setUp(self):
        self.t=fixtures.FormalPortsTests();self.t.setUp()
        self.a=self.t.a;self.s=self.t.s
        self.env={'GITHUB_REPOSITORY':h.REPO,'GITHUB_REF':'refs/heads/'+h.BRANCH,
                  'GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_RUN_ATTEMPT':'1',
                  'GITHUB_JOB':'result_write','GITHUB_ACTOR':h.ACTOR,'GITHUB_TRIGGERING_ACTOR':h.ACTOR,
                  'GITHUB_SHA':self.s['runner_sha'],'GITHUB_RUN_ID':str(self.t.e['run_id']),
                  'CPS_FORMAL_NEEDS_JSON':json.dumps({'admit':{'result':'success','outputs':{'payload':'{}'}},
                       'claim_read':{'result':'success','outputs':{'payload':'{}'}}})}
        self.req=[]
    def request(self,method,path):
        self.req.append((method,path))
        if '/actions/runs/' in path:
            return {'id':self.t.e['run_id'],'head_sha':self.s['runner_sha'],'head_branch':h.BRANCH,
                    'workflow_id':123,'path':h.WORKFLOW}
        if '/actions/workflows/' in path:
            return {'total_count':2,'workflow_runs':[{'id':self.t.e['run_id']},{'id':999}]}
        raise AssertionError(path)

    def test_reject_duplicate_run_and_wrong_branch_before_records(self):
        with self.assertRaises(CandidateError):h.live_entry()
        with patch.object(h,'record',side_effect=AssertionError('early record')):
            with self.assertRaises(CandidateError):h.prepare(self.env,hcall:=self.request,'result_write',now=10)
            self.assertEqual(len(self.req),2)
            with self.assertRaises(CandidateError):h.prepare(self.env|{'GITHUB_REF':'refs/heads/main'},hcall,'result_write',now=10)
        self.assertEqual(len(self.req),2)

    def test_full_precheck_binding_only_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=h.P+'/ANALYTICAL_FORMAL_BUNDLE_CP128_CANDIDATE.json'
            (root/path).parent.mkdir(parents=True);(root/path).write_bytes(b'fixture')
            env=self.env|{'CPS_FORMAL_ASSEMBLY':tmp,'CPS_FORMAL_OWNER_COMMIT':'a'*40,'CPS_FORMAL_OWNER_PIN':'a'*64,
                'CPS_FORMAL_FREEZE_COMMIT':'b'*40,'CPS_FORMAL_FREEZE_PIN':'b'*64,
                'CPS_FORMAL_SEED_COMMIT':'c'*40,'CPS_FORMAL_SEED_PIN':'c'*64,'CPS_FORMAL_BUNDLE_PIN':'d'*64}
            seed={'kind':'FORMAL_DEV_SEED_ATTESTATION','owner_pin':'a'*64,'freeze_pin':'b'*64,
              'control':{},'output':{},'bindings':{r:{'host':'artificial','login':'artificial','database':'artificial'} for r in ROLE_SQL},
              'ca_path':'artificial','ca_pin':'1'*64,'expected_anchor_head':'e'*40,'adjudication_commit':'f'*40,
              'toolchain':{'artificial':True},'inventory_path':path}
            run={'id':self.t.e['run_id'],'head_sha':self.s['runner_sha'],'head_branch':h.BRANCH,'workflow_id':123,'path':h.WORKFLOW}
            jobs=[{'name':n,'id':i+1,'run_id':self.t.e['run_id'],'head_sha':self.s['runner_sha'],
                   'status':'in_progress' if n=='result_write' else 'completed',
                   'conclusion':None if n=='result_write' else 'success'}
                  for i,n in enumerate(['admit','claim_read','result_write'])]
            def call(method,route):
                self.req.append(route)
                if '/jobs?' in route:return {'total_count':len(jobs),'jobs':jobs}
                if '/workflows/' in route:return {'total_count':1,'workflow_runs':[{'id':self.t.e['run_id']}]}
                return run
            def rec(call,path,commit,pin,**kw):
                return (b'fixture',{'scope':self.s} if path==h.OWNER else seed if path==h.SEED else {})
            with patch.object(h,'record',side_effect=rec),patch.object(h,'checked_ca',return_value=root/'ca'),patch.object(h,'admit',return_value=self.a):
                a,_,_,md,_,_=h.prepare(env,call,'result_write',now=10,head_reader=lambda _:self.s['runner_sha'],
                    measure_fn=lambda *a:{},tool_reader=lambda e:({'artificial':True},root/'aws'))
                self.assertEqual(a,self.a);self.assertEqual(set(md),{'decision','receipt','provenance'})
                with self.assertRaises(CandidateError):h.prepare(env,call,'result_write',now=10,head_reader=lambda _:self.s['runner_sha'],
                    measure_fn=lambda *a:{},tool_reader=lambda e:({'different':True},root/'aws'))

    def test_pinned_record_and_mutation(self):
        raw=canonical({'artificial':True});pin=sha(raw)
        import base64
        def call(m,p):
            self.assertEqual(m,'GET')
            self.assertEqual(p,h.ROOT+'/contents/'+h.OWNER+'?ref='+'a'*40)
            return {'type':'file','path':h.OWNER,'encoding':'base64','size':len(raw),
                    'content':base64.b64encode(raw).decode()}
        self.assertEqual(h.record(call,h.OWNER,'a'*40,pin),(raw,{'artificial':True}))
        with self.assertRaises(CandidateError):h.record(call,h.OWNER,'a'*40,'9'*64)
        with self.assertRaises(CandidateError):h.record(call,'other','a'*40,pin)

    def test_lazy_ro_and_fixed_roles(self):
        invoked=[]
        env=self.env|{'CPS_FORMAL_S3_RO_JSON':'{"artificial":"fixture"}'}
        provider=h.role_provider(env,self.a,{},'result_write',{'decision':b'fixture'},Path('/tmp/unused'),
                   Path('/tmp/aws'),storage_binder=lambda *a:(invoked.append(a),'PORT')[1])
        with self.assertRaises(CandidateError):provider('output_answer')
        factory=provider('prepared_s3_ro')
        self.assertEqual(invoked,[])
        self.assertEqual(factory(),'PORT')
        self.assertEqual(len(invoked),1)
        self.assertEqual(h.needs_metadata(self.env,'result_write'),{'admit':{},'claim_read':{}})
        with self.assertRaises(CandidateError):h.needs_metadata(self.env,'review_write')

    def test_precheck_no_provider_and_readiness_not_delivered(self):
        plan=(self.a,{'expected_anchor_head':'a'*40},{},{},Path('/tmp/ca'),Path('/tmp/aws'))
        self.assertEqual(h.execute_candidate(self.env,'result_write',now=10,call=None,precheck=True,
                  prepare_fn=lambda *a,**k:plan,provider_factory=lambda *a: self.fail('precheck credentials')),
                  {'status':'ADMISSION_PASS_NO_ROLE_CREDENTIAL'})
        with patch.object(h,'needs_metadata',return_value={}),patch.object(h,'dispatch_stage',
                      return_value={'status':'PENDING_HUMAN_REVIEW','packet_sha256':'a'*64}):
            res=h.execute_candidate(self.env,'delivery',now=10,call=None,prepare_fn=lambda *a,**k:plan,
                        provider_factory=lambda *a:None)
        self.assertEqual(res['status'],'READY_FOR_PRIVATE_OWNER_DELIVERY')

class ConnectorTests(unittest.TestCase):
    def setUp(self):
        self.t=fixtures.FormalPortsTests();self.t.setUp()
        self.a=self.t.a;self.data=b'x'*(CHUNK+15)
        self.v={'stage':'REVIEW','scope_sha':scope_digest(self.t.s),'review_status':'PENDING_HUMAN_REVIEW',
                'package_sha256':'b'*64,'packet_sha256':sha(self.data),'result_sha256':'c'*64}
        self.calls=[];self.corrupt=False
    def runner(self,**kw):
        self.calls.append(kw)
        self.assertEqual((kw['project_id'],kw['branch_id'],kw['database_name'],kw['role_name']),
                         (PROJECT,BRANCH,DB,ROLES['output_delivery']))
        q=kw['sql'];self.assertIn('cps_asset_output.read_packet(',q);self.assertNotIn('read_package',q)
        row={'pin':self.v['packet_sha256'],'n':len(self.data)}
        if 'substring' in q:
            import re
            off=int(re.search(r'from (\d+) for',q).group(1))-1
            row['b']=self.data[off:off+CHUNK].hex()
            if self.corrupt:row['b']='0'+row['b'][1:]
        return {'data':{'truncated':False,'totalRowCount':1,'rows':[row]}}
    def test_packet_chunks_fixed_role_and_digest(self):
        p=ReviewConnectorCandidate(self.a,self.v,'output_delivery',self.runner)
        args=(self.t.s['authorization_id'],scope_digest(self.t.s),self.v['package_sha256'])
        self.assertEqual(p('output_delivery',DELIVER,args),(self.v['packet_sha256'],self.data))
        self.assertEqual(len(self.calls),3)
        with self.assertRaises(CandidateError):p('output_verify',VERIFY,args)
        self.corrupt=True
        with self.assertRaises(CandidateError):p('output_delivery',DELIVER,args)
    def test_answer_insert_once_and_no_retry_after_ambiguous_failure(self):
        def run(**kw):
            self.calls.append(kw)
            self.assertEqual(kw['role_name'],ROLES['output_answer'])
            self.assertIn('publish_answers(',kw['sql'])
            raise RuntimeError('artificial ambiguous failure')
        p=ReviewConnectorCandidate(self.a,self.v,'output_answer',run)
        args=(self.t.s['authorization_id'],scope_digest(self.t.s),self.v['result_sha256'],self.v['package_sha256'],b'{}',b'{}')
        with self.assertRaises(RuntimeError):p('output_answer',ANSWER,args)
        with self.assertRaises(CandidateError):p('output_answer',ANSWER,args)
        self.assertEqual(len(self.calls),1)

    def test_answer_success_then_exact_readback_only(self):
        m=b'{"fixture":true}\n';body=b'{"answers":"artificial"}\n';pin=sha(m)
        def run(**kw):
            self.calls.append(kw);q=kw['sql']
            if kw['role_name']==ROLES['output_answer']:
                self.assertIn(m.hex(),q);self.assertIn(body.hex(),q);row={'pin':pin}
            else:
                self.assertEqual(kw['role_name'],ROLES['output_verify'])
                self.assertIn("'ANSWERS'",q)
                if 'doc2 IS NULL' in q:row={'pin':pin,'no_doc2':True}
                else:
                    b=m if 'octet_length(manifest)' in q else body
                    row={'pin':pin,'n':len(b)}
                    if 'substring' in q:row['b']=b.hex()
            return {'data':{'truncated':False,'totalRowCount':1,'rows':[row]}}
        args=(self.t.s['authorization_id'],scope_digest(self.t.s),self.v['result_sha256'],self.v['package_sha256'],m,body)
        w=ReviewConnectorCandidate(self.a,self.v,'output_answer',run)
        self.assertEqual(w('output_answer',ANSWER,args),pin)
        reader=ReviewConnectorCandidate(self.a,self.v,'output_verify',run)
        self.assertEqual(reader('output_verify',VERIFY,args[:2]+('ANSWERS',)),(pin,m,body,None))
        with self.assertRaises(CandidateError):reader('output_verify',VERIFY,args[:2]+('RESULT',))
        self.assertEqual(len(self.calls),6)
