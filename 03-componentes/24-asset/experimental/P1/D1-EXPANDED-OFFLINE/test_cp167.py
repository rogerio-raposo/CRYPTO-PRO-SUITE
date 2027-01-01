import os,tempfile,unittest,sqlite3
from pathlib import Path
from hashlib import sha256
from decimal import Decimal as D
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from expanded_scope import EXPERIMENT,scope,ASSETS,BLOCKS,TF_US,manifest
from expanded_source import archive_keys,canonical
from expanded_preparation import prepare
from expanded_executor import metric_diagnostics,measure_structure
from expanded_offline_flow import *
from expanded_diagnostics import GROUPS
from expanded_selection import registry
from expanded_pipeline import fixture_cells
from scored_metrics import Metric
from test_source_expanded import artificial_zip

def sign(body,key):
    raw=canonical({'body':body,'signature':key.sign(canonical(body)).hex()})
    return raw,sha256(raw).hexdigest(),key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()

class MockFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Sparse artificial native candles; enough to retain some complete
        # buckets but intentionally insufficient density and delay support.
        archives={(a,m):artificial_zip(a,m,list(range(120))) for a,m in archive_keys()}
        cls.receipt,cls.cells=prepare(archives)
        cls.adjkey=Ed25519PrivateKey.generate();cls.owner=Ed25519PrivateKey.generate();cls.signer=Ed25519PrivateKey.generate()
        cls.adjraw,cls.adjpin,cls.adjpub=sign(adjudication_body(cls.receipt,cls.cells),cls.adjkey)
        cls.codepin='1'*64;cls.m=manifest(cls.codepin,SPEC_SHA);cls.fixture_run='FIXTURE-'+'a'*32
        cls.cap=32*1024*1024;cls.expiry=100;cls.receiptpin=cls.receipt['receipt_sha256']
        cls.grant,cls.grantpin,cls.grantpub=sign(authorization(cls.fixture_run,cls.m,cls.receiptpin,cls.adjpin,cls.cap,cls.expiry),cls.owner)
        cls.calls=0
    def options(self,d):
        def loader():
            self.calls+=1
            return self.receipt,self.cells
        return dict(scope_manifest=self.m,code_pin=self.codepin,spec_path=os.environ['CPS_FIXTURE_SPEC'],grant_raw=self.grant,
                    grant_pin=self.grantpin,grant_public=self.grantpub,now=1,run_id=self.fixture_run,receipt_pin=self.receiptpin,
                    adjudication_raw=self.adjraw,adjudication_pin=self.adjpin,adjudication_public=self.adjpub,cap=self.cap,expiry=self.expiry,
                    loader=loader,ledger=FixtureLedger(Path(d)/'control.sqlite'),writer=MockOutput(Path(d)/'evidence.sqlite'),
                    reader=MockOutput(Path(d)/'evidence.sqlite'),signer=self.signer.sign,terminal_public=self.signer.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex())
    def test_01_negative_preclaim(self):
        with tempfile.TemporaryDirectory() as d:
            opts=self.options(d);before=self.calls
            for changes in ({'now':100},{'grant_pin':'2'*64},{'code_pin':'2'*64},{'run_id':'ASSET-P1-D1-002'},
                            {'adjudication_pin':'3'*64},{'cap':1},{'grant_public':self.adjpub}):
                with self.assertRaises(ValueError):execute(**(opts|changes))
            self.assertEqual(self.calls,before)
            with self.assertRaises(RuntimeError):formal_entry()
    def test_02_adjudication_tamper(self):
        with self.assertRaises(ValueError):admit_adjudicated(self.receipt,self.cells,self.receiptpin,self.adjraw,'2'*64,self.adjpub)
        with self.assertRaises(ValueError):admit_adjudicated(self.receipt,self.cells,self.receiptpin,self.adjraw,self.adjpin,self.grantpub)
        cells=admit_adjudicated(self.receipt,self.cells,self.receiptpin,self.adjraw,self.adjpin,self.adjpub)
        self.assertEqual(set(cells),set(scope('DEV')))
        self.assertTrue(all(x['coverage']['missing']>0 for x in cells.values()))
    def test_03_full_one_shot_flow(self):
        with tempfile.TemporaryDirectory() as d:
            opts=self.options(d);out=execute(**opts)
            doc=opts['reader'].readback(self.fixture_run,out['package_sha256'],self.cap)
            self.assertEqual(doc['selection']['status'],'INCONCLUSIVE')
            self.assertIsNone(doc['candidate_lock']);self.assertFalse(doc['formal_execution_authorized'])
            self.assertEqual(len(doc['groups']['entries']),6)
            self.assertEqual(sum(len(v['detectors']['entries']) for _,v in doc['evidence']['entries']),114)
            before=self.calls
            with self.assertRaises(ValueError):execute(**opts)
            self.assertEqual(self.calls,before)
            with self.assertRaises(ValueError):opts['reader'].readback(self.fixture_run,'3'*64,self.cap)
            self.assertEqual(sha256(out['terminal_raw']).hexdigest(),out['terminal_sha256'])
            with sqlite3.connect(opts['writer'].path) as db:db.execute("UPDATE expanded_fixture_output SET body=?",(b'{}',))
            with self.assertRaises(ValueError):opts['reader'].readback(self.fixture_run,out['package_sha256'],self.cap)

class Diagnostics(unittest.TestCase):
    def test_metric_registry_and_folds(self):
        rows={(a,b):{'SwingDensity':Metric(D(1),1,100,D('.01'),'VALID','OK','TWO_SIDED')} for a in ASSETS for b in BLOCKS}
        value=metric_diagnostics(rows)
        self.assertEqual(len(value['references']['SwingDensity']['reference']['folds']),12)
        self.assertEqual(len(value['flags']),24)
        self.assertFalse(value['recurrence']['repeated_metric'])

    def test_structural_evidence(self):
        spec=read_spec(os.environ['CPS_FIXTURE_SPEC']);tf='1d';cells=fixture_cells(spec,tf)
        for (a,b),v in cells.items():
            w=scope('DEV')[a,tf,b];islands={}
            for r in v['rows']:
                i=islands.setdefault(r['analysis_island_id'],{'scored_bars':0,'prefix_bars':0})
                i['scored_bars' if r['open_time_us']>=w.start_us else 'prefix_bars']+=1
            nkept=sum(i['scored_bars'] for i in islands.values());n=(w.end_us-w.start_us)//TF_US[tf]
            v['coverage']=dict(expected=n,score_kept=nkept,missing=n-nkept,islands=islands)
        d=next(iter(registry(tf,'M2')))
        a,e,p,detail=measure_structure(spec,tf,'M2',(d,),cells)
        self.assertEqual((len(a),len(e),len(p),len(detail)),(18,33,18,33))
        self.assertTrue(all(len(v['cells'])==24 and len(v['diagnostics']['flags'])>0 for v in p.values()))
