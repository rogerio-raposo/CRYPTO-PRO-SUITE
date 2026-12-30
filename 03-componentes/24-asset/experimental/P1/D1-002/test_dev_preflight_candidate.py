import copy, unittest
from unittest.mock import patch
from dev_preflight_candidate import *
from test_dev_analytical_candidate import fixture
from test_dev_runtime_candidate import MockAWS, test_scope

def case():
    s=test_scope()|{'mode':'REAL_DEV_ANALYTICAL_CANDIDATE','purpose':'READONLY_BYTES_PREFLIGHT',
                    'dataset_manifest':MANIFEST,'adjudication':DECISION}
    raw=canonical({'kind':'OWNER_APPROVAL_RECORDED','decision':s['purpose'],
                   'decision_reference':'SYNTHETIC TEST OF RECORD FORMAT ONLY',
                   'scope':s,'issued_at':1,'expires_at':100})
    run={'event':'workflow_dispatch','run_attempt':1,'id':123,'head_sha':s['runner_sha'],
         'path':WORKFLOW,'status':'in_progress','repository':{'full_name':REPO},
         'head_repository':{'full_name':REPO},'actor':{'login':ACTOR},
         'triggering_actor':{'login':ACTOR}}
    identity={k:s[k] for k in ('runner_sha','code_sha','config_sha','dependencies_sha')}
    return s,raw,sha(raw),run,identity

class PreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m,cls.blobs=fixture()
    def test_complete_synthetic_byte_check_no_replay(self):
        aws=MockAWS();prefix='d1-002-analytics/synthetic-only/preflight/'
        aws.objects={prefix+k:v for k,v in self.blobs.items()}
        raw=canonical(self.m)
        with patch('dev_analytical_candidate.replay',side_effect=AssertionError('detector called')):
            r=synthetic_preflight(raw,sha(raw),aws)
        self.assertEqual(len(r['cells']),32)
        self.assertEqual(r['objects'],len(aws.calls),64)
        self.assertTrue(all(m=='RO' and a[1]=='get-object' for m,a in aws.calls))
        self.assertTrue(all(c['islands']==3 for c in r['cells']))
        self.assertEqual(r['evidence_sha256'],sha(canonical({k:v for k,v in r.items() if k!='evidence_sha256'})))
        self.assertFalse(r['formal_execution_authorized'])
    def test_last_byte_corruption_fails_no_detector(self):
        aws=MockAWS();prefix='d1-002-analytics/synthetic-only/preflight/'
        aws.objects={prefix+k:v for k,v in self.blobs.items()}
        last=sorted(self.m['cells'],key=lambda c:(c['asset'],c['timeframe'],c['segment']))[-1]
        k=prefix+last['analytical']['path'];aws.objects[k]=b'X'+aws.objects[k][1:]
        raw=canonical(self.m)
        with patch('dev_analytical_candidate.replay',side_effect=AssertionError('detector called')),self.assertRaises(CandidateError):
            synthetic_preflight(raw,sha(raw),aws)
        self.assertEqual(len(aws.calls),64)
    def test_actual_authority_pins_and_identity(self):
        s,raw,pin,run,i=case()
        self.assertEqual(authorize_preflight(s,raw,pin,10,run,actual_identity=i)['run_id'],123)
        for bad in [run|{'path':'unrelated.yml'},run|{'run_attempt':2},run|{'status':'completed'},
                    run|{'triggering_actor':{'login':'other'}},run|{'head_repository':{'full_name':'fork/repo'}},
                    run|{'head_sha':'9'*40}]:
            with self.assertRaises(CandidateError):authorize_preflight(s,raw,pin,10,bad,actual_identity=i)
        with self.assertRaises(CandidateError):authorize_preflight(s,raw,pin,10,run,actual_identity=i|{'code_sha':'9'*64})
        with self.assertRaises(CandidateError):authorize_preflight(s,raw,pin,100,run,actual_identity=i)
        with self.assertRaises(CandidateError):authorize_preflight(s,raw,'9'*64,10,run,actual_identity=i)
    def test_real_metadata_failure_before_any_port(self):
        s,raw,pin,run,i=case();aws=MockAWS()
        with self.assertRaises(CandidateError):
            verified_readonly_candidate(s,raw,pin,10,run,actual_identity=i,decision=b'{}',
                                        receipt=b'{}',provenance=b'{}',aws=aws)
        self.assertEqual(aws.calls,[])
        with self.assertRaises(CandidateError):live_entry(aws)
        self.assertEqual(aws.calls,[])
    def test_manifest_range_and_digest(self):
        def port(mode,argv):
            self.assertEqual(mode,'RO');self.assertEqual(argv[argv.index('--key')+1],MANIFEST_KEY)
            self.assertEqual(argv[argv.index('--range')+1],f'bytes=0-{MANIFEST_CAP-1}')
            b=canonical({});Path(argv[-3]).write_bytes(b)
            return canonical({'ContentLength':len(b),'ContentRange':f'bytes 0-{len(b)-1}/{len(b)}'})
        with patch('dev_preflight_candidate.MANIFEST',sha(canonical({}))):
            self.assertEqual(read_manifest(port),canonical({}))
        with self.assertRaises(CandidateError):read_manifest(port)
        def short(mode,argv):
            port(mode,argv);return canonical({'ContentLength':3,'ContentRange':'bytes 0-2/4'})
        with self.assertRaises(CandidateError):read_manifest(short)


class BundleIdentityTests(unittest.TestCase):
    def test_exact_inventory_and_failure(self):
        import tempfile
        import dev_runtime_identity as ident
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'code').mkdir()
            for n,b in [('code/x.py',b'x=1'),('config.json',b'{}'),('deps.lock',b'p==1')]:
                (p/n).write_bytes(b)
            files={n:sha((p/n).read_bytes()) for n in ('code/x.py','config.json','deps.lock')}
            d={'status':'CANDIDATE_NOT_EXECUTION_FREEZE','files':files,'python_roots':['code'],
               'core_versions':{'p':'1'},'config_path':'config.json','lock_path':'deps.lock'}
            raw=ident.canonical(d);pin=sha(raw);run='2'*40
            def measure():return ident.measure(raw,pin,p,run,version_reader=lambda n:'1')
            self.assertEqual(measure()['config_sha'],files['config.json'])
            with self.assertRaises(ValueError):ident.measure(raw,pin,p,run,version_reader=lambda n:'2')
            (p/'code'/'shadow.py').write_text('x=2')
            with self.assertRaises(ValueError):measure()
            (p/'code'/'shadow.py').unlink()
            (p/'code'/'x.py').write_text('x=9')
            with self.assertRaises(ValueError):measure()


class PortTests(unittest.TestCase):
    def test_narrow_adapter_no_secret_or_network_side_effect(self):
        import tempfile, types, sys
        import dev_preflight_storage_port as port
        key=PREPARED+'fixture.jsonl.gz'
        allowed={PREPARED+f'fixture-{i}.jsonl.gz':2 for i in range(63)}|{key:2}
        calls=[]
        def mock(cmd,**kw):
            calls.append((cmd,kw));return types.SimpleNamespace(returncode=0,stdout=b'{}',stderr=b'')
        cred={'AWS_ENDPOINT_URL_S3':port.ENDPOINT,'AWS_REGION':'us-east-1',
              'AWS_ACCESS_KEY_ID':'FAKE_TEST_ONLY','AWS_SECRET_ACCESS_KEY':'FAKE_TEST_ONLY'}
        with patch.object(port,'real_input_inventory',return_value=({}, {}, allowed)):
            f=port.bind_readonly(b'fixture',cred,sys.executable,invoke=mock)
        self.assertFalse(calls)
        with tempfile.TemporaryDirectory() as d:
            argv=['s3api','get-object','--bucket',BUCKET,'--key',key,'--range','bytes=0-1',
                  str(Path(d)/'body'),'--output','json']
            for mode,a in [('RW',argv),('RO',argv[:1]+['put-object']+argv[2:]),
                           ('RO',argv[:5]+['wrong']+argv[6:]),
                           ('RO',argv[:7]+['bytes=0-2']+argv[8:])]:
                with self.assertRaises(CandidateError):f(mode,a)
            self.assertFalse(calls)
            self.assertEqual(f('RO',argv),b'{}')
            self.assertEqual(len(calls),1)
            cmd,kw=calls[0]
            self.assertEqual(kw['env']['AWS_MAX_ATTEMPTS'],'1')
            self.assertTrue(kw['env']['AWS_CONFIG_FILE'].endswith('/config'))
            self.assertNotIn('FAKE_TEST_ONLY',cmd)
            self.assertEqual(kw['timeout'],35)


class HostedCompositionTests(unittest.TestCase):
    def test_no_secret_read_before_identity_and_approval(self):
        import dev_preflight_hosted_candidate as hosted
        s,raw,pin,run,i=case()
        def deny():raise AssertionError('secret read before admission')
        kwargs=dict(scope=s,owner_record=raw,owner_record_pin=pin,now=10,api_run=run,
                    inventory=b'{}',inventory_pin='9'*64,checkout=Path.cwd(),
                    runner_sha=s['runner_sha'],decision=b'{}',receipt=b'{}',provenance=b'{}',
                    credential_reader=deny,aws_binary='/not-a-client')
        with self.assertRaises(ValueError):hosted.execute_candidate(**kwargs)
        with patch.object(hosted,'measure',return_value=i):
            with self.assertRaises(CandidateError):hosted.execute_candidate(**(kwargs|{'now':100}))
            with self.assertRaises(CandidateError):hosted.execute_candidate(**kwargs)

if __name__=='__main__':unittest.main()
