"""CP176 candidate tests; artificial data only for analytical computations."""
import copy,json,os,pathlib,sqlite3,subprocess,sys,tempfile,time,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import local_dev_cp176 as m
m.path_setup()
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import test_cp167
import expanded_executor_cp175 as candidate
from expanded_preparation import _admitted_rows
from synthetic_gate import read_spec
from dev_selection_candidate import plain

F="1"*64
G="2"*64
TEST_EXPERIMENT="CP176-SYNTHETIC-NOT-MARKET"
TEST_MODE="SYNTHETIC_LOCAL_CONTROL_TEST"
TEST_RUN="FIXTURE-CP176"
CTX={"input_roster_sha256":"a"*64,"kind":"SYNTHETIC_ONLY"}
def settings():
    return dict(EXPERIMENT=TEST_EXPERIMENT,MODE=TEST_MODE,RUN=TEST_RUN,ROSTER=CTX["input_roster_sha256"],ADMISSION=m.sha(m.canonical(CTX)))
def public(key):return key.public_key().public_bytes_raw().hex()
def envelope(key,body):
    b=m.canonical({"body":body,"signature":key.sign(m.canonical(body)).hex()});return b,m.sha(b)
def synthetic_body():
    test_cp167.MockFlow.setUpClass()
    data=_admitted_rows(test_cp167.MockFlow.receipt,test_cp167.MockFlow.cells)
    v=candidate.result(read_spec(m.ROOT/m.FIXTURE),data,{"mode":"SYNTHETIC_ONLY"})
    return dict(experiment=TEST_EXPERIMENT,mode=TEST_MODE,phase="DEV",run_id=TEST_RUN,attempt=1,freeze_sha256=F,grant_sha256=G,fixture_spec_sha256=m.SPEC_PIN,admission=CTX,algorithm_scope=v["experiment"],formal_execution_authorized=False,candidate_lock=None,review_status="NOT_AUTHORIZED",selection=v["selection"]|{"scope":TEST_EXPERIMENT},groups={"entries":[[k,r|{"scope":TEST_EXPERIMENT}] for k,r in v["groups"]["entries"]]},evidence=v["evidence"])

class Controls(unittest.TestCase):
    def test_grant_signature_expiry_wrong_scope(self):
        k=Ed25519PrivateKey.generate();f={"grant_public":public(k)}
        with tempfile.TemporaryDirectory() as t, patch.multiple(m,**settings()):
            p=pathlib.Path(t)/"grant"
            b=m.grant_body(F,"OWNER_EXPLICIT_EXECUTION_APPROVAL:"+F,10,20);raw,pin=envelope(k,b);p.write_bytes(raw)
            self.assertEqual(m.check_grant(f,F,p,pin,11),raw)
            for now in (9,20):
                with self.assertRaises(ValueError):m.check_grant(f,F,p,pin,now)
            with self.assertRaises(ValueError):m.check_grant(f,"3"*64,p,pin,11)
            with self.assertRaises(ValueError):m.check_grant({"grant_public":public(Ed25519PrivateKey.generate())},F,p,pin,11)
            with self.assertRaises(ValueError):m.grant_body(F,"APPROVED_ROUTE_ONLY",10,20)
    def test_one_shot_failure_no_retry(self):
        with tempfile.TemporaryDirectory() as t,patch.multiple(m,**settings()):
            p=pathlib.Path(t)/"run";m.claim(p,G);self.assertTrue(m.claimed(p,G));m.fail(p);self.assertFalse(m.claimed(p,G))
            with self.assertRaises(ValueError):m.claim(p,G)
            self.assertFalse((p/"complete").exists())
    def test_exclusive_marker(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/"marker";m.exclusive(p,b"1")
            with self.assertRaises(FileExistsError):m.exclusive(p,b"2")
            self.assertEqual(p.read_bytes(),b"1")
    def test_output_cap_and_canonical(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/"one";v={"z":"Á","a":[1,False]}
            ans=m.bounded_write(p,v,len(m.canonical(v)));self.assertEqual(ans["sha256"],m.sha(m.canonical(v)));self.assertEqual(m.digest_stream(v),ans["sha256"])
            with self.assertRaises(ValueError):m.bounded_write(pathlib.Path(t)/"two",v,len(m.canonical(v))-1)
    def test_os_caps(self):
        code="import resource,sys;sys.path.insert(0,sys.argv[1]);import local_dev_cp176 as m;m.restrict(2,512*1024**2);assert resource.getrlimit(resource.RLIMIT_AS)==(512*1024**2,)*2;assert resource.getrlimit(resource.RLIMIT_CPU)==(2,2)"
        subprocess.run([sys.executable,"-I","-B","-c",code,str(m.ROOT/"cp176-code")],check=True,timeout=10)
    def test_parent_guard(self):
        code="import sys;sys.path.insert(0,sys.argv[1]);import local_dev_cp176 as m;m.parent_guard(int(sys.argv[2]))"
        subprocess.run([sys.executable,"-I","-B","-c",code,str(m.ROOT/"cp176-code"),str(os.getpid())],check=True,timeout=10)
        r=subprocess.run([sys.executable,"-I","-B","-c",code,str(m.ROOT/"cp176-code"),"1"],capture_output=True,timeout=10)
        self.assertNotEqual(r.returncode,0)
    def test_wall_alarm(self):
        code="import time,sys;sys.path.insert(0,sys.argv[1]);import local_dev_cp176 as m;m.restrict(1,512*1024**2);time.sleep(5)"
        r=subprocess.run([sys.executable,"-I","-B","-c",code,str(m.ROOT/"cp176-code")],timeout=10);self.assertEqual(r.returncode,124)
    def test_sign_terminal(self):
        k=Ed25519PrivateKey.generate()
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/"key";p.write_bytes(k.private_bytes_raw());body={"mode":"SYNTHETIC_ONLY"}
            raw=m.sign_terminal(body,p,public(k));self.assertEqual(json.loads(raw)["body"],body)
            with self.assertRaises(ValueError):m.sign_terminal(body,p,public(Ed25519PrivateKey.generate()))

class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.body=synthetic_body()
    def test_independent_readback_full_roster(self):
        with tempfile.TemporaryDirectory() as t,patch.multiple(m,**settings()):
            p=pathlib.Path(t)/"result.json";doc=m.result_envelope(self.body);m.bounded_write(p,doc,m.CAP)
            # Fresh isolated subprocess parses and checks complete artificial evidence.
            cmd=[sys.executable,"-I","-B",__file__,"read-test",str(p)]
            r=subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=60)
            self.assertEqual(json.loads(r.stdout)["result_sha256"],doc["result_sha256"])
            bad=copy.deepcopy(self.body);bad["evidence"]["entries"][0][1]["detectors"]["entries"].pop()
            p.unlink();m.bounded_write(p,m.result_envelope(bad),m.CAP)
            with self.assertRaises(ValueError):m.package_meta(p,F,G,m.CAP)
    def test_structural_readback_roster(self):
        # Force one retained M2 coordinate for technical sizing/shape only;
        # do not claim the artificial detector stage selected it scientifically.
        from expanded_pipeline import fixture_cells,compose_all
        from expanded_scope import scope
        from expanded_selection import registry
        from scored_metrics import TF_US
        spec=read_spec(m.ROOT/m.FIXTURE);tf="1d";method="M2";cells=fixture_cells(spec,tf)
        for (a,b),v in cells.items():
            w=scope("DEV")[a,tf,b];islands={}
            for r in v["rows"]:
                i=islands.setdefault(r["analysis_island_id"],{"scored_bars":0,"prefix_bars":0})
                i["scored_bars" if r["open_time_us"]>=w.start_us else "prefix_bars"]+=1
            n=sum(i["scored_bars"] for i in islands.values());expected=(w.end_us-w.start_us)//TF_US[tf]
            v["coverage"]=dict(expected=expected,score_kept=n,missing=expected-n,islands=islands)
        d=next(iter(registry(tf,method)));ass,edges,profiles,details=candidate.measure_structure(spec,tf,method,(d,),cells)
        v=copy.deepcopy(self.body)
        for k,g in v["groups"]["entries"]:
            if tuple(k)==(tf,method):
                g["detector_stage"]={"status":"DIAGNOSTIC_REPRESENTATIVES","selected":["|".join(d)]}
                g["status"]="INCONCLUSIVE";g["candidates"]=[]
        for k,e in v["evidence"]["entries"]:
            if tuple(k)==(tf,method):e.update(plain(dict(assessments=ass,structural_edges=edges,profiles=profiles,edge_details=details)))
        v["selection"]=plain(compose_all({tuple(k):g|{"scope":v["algorithm_scope"]} for k,g in v["groups"]["entries"]}))|{"scope":TEST_EXPERIMENT}
        with patch.multiple(m,**settings()):
            doc=m.result_envelope(v);self.assertEqual(m.result_scope(doc,F,G),doc["result_sha256"])
            for k,e in v["evidence"]["entries"]:
                if tuple(k)==(tf,method):e["edge_details"]["entries"].pop()
            with self.assertRaises(ValueError):m.result_scope(m.result_envelope(v),F,G)
    def test_dispatch_success_and_failure(self):
        # Exercise production dispatch/worker/reader control flow with exclusively
        # synthetic precomputed body. No real worker_result invocation.
        for success in (True,False):
            with tempfile.TemporaryDirectory() as t,patch.multiple(m,**settings()):
                p=pathlib.Path(t);run=p/"run";owner=Ed25519PrivateKey.generate();terminal=Ed25519PrivateKey.generate()
                (p/"terminal.key").write_bytes(terminal.private_bytes_raw())
                freeze={"grant_public":public(owner),"terminal_public":public(terminal)}
                now=int(time.time());grant=m.grant_body(F,"OWNER_EXPLICIT_EXECUTION_APPROVAL:"+F,now-1,now+100)
                raw,gpin=envelope(owner,grant);g=p/"grant";g.write_bytes(raw)
                body=self.body|{"grant_sha256":gpin}
                def run_child(argv,**kw):
                    if "worker" in argv:
                        if not success:raise subprocess.TimeoutExpired(argv,1)
                        m.worker(F,gpin)
                    else:m.reader(F,gpin)
                with patch.multiple(m,PRIVATE=p,RUN_HOME=run),patch.object(m,"verify_freeze",return_value=(freeze,m.canonical(freeze))),patch.object(m,"restrict"),patch.object(m,"worker_result",return_value=body),patch.object(subprocess,"run",side_effect=run_child):
                    if success:
                        m.dispatch(F,g,gpin);self.assertTrue((run/"complete"/"terminal.json").exists())
                        self.assertEqual(len(list((run/"complete").iterdir())),5)
                    else:
                        with self.assertRaises(subprocess.TimeoutExpired):m.dispatch(F,g,gpin)
                        self.assertFalse((run/"complete").exists())
                    with sqlite3.connect(run/"claim.sqlite") as db:
                        self.assertEqual(db.execute("SELECT status FROM claims").fetchone()[0],"COMPLETE" if success else "FAILED")
                    with self.assertRaises(ValueError):m.dispatch(F,g,gpin)
if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="read-test":
        with patch.multiple(m,**settings()):print(json.dumps(m.package_meta(pathlib.Path(sys.argv[2]),F,G,m.CAP)))
    else:unittest.main()
