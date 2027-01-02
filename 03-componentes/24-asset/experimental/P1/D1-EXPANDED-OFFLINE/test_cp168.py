import io,os,zipfile,unittest
from pathlib import Path
from hashlib import sha256
from test_source_expanded import artificial_zip
import expanded_real_preparation as rp
import expanded_transport as tr

def one_archive(asset,month,closes):
    start,end=rp.bounds(month);name=f'{asset}-1h-{month}';out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        rows=[]
        for i,offset in enumerate(closes):
            t=start//1000+i*3600000;rows.append(f'{t},100,101,99,100,1,{t+offset},100,1,0,0,0\n')
        z.writestr(name+'.csv',''.join(rows))
    data=out.getvalue();return data,(sha256(data).hexdigest()+'  '+name+'.zip\n').encode()

class Transport(unittest.TestCase):
    def test_exact_scope(self):
        p=rp.source_plan();self.assertEqual(len(p),132)
        self.assertEqual(len({r['url'] for r in p}),132)
        for r in p:
            self.assertEqual(tr._request_spec(r['url'],rp.ZIP_LIMIT)[1],rp.ZIP_LIMIT)
            self.assertEqual(tr._request_spec(r['url']+'.CHECKSUM',rp.CHECKSUM_LIMIT)[1],rp.CHECKSUM_LIMIT)
        for bad in [p[0]['url']+'?x=1',p[0]['url'].replace('https:','http:'),p[0]['url'].replace('data.binance.vision','evil.invalid'),p[0]['url'].replace('2021-04','2022-04'),p[0]['url'].replace('/1h/','/4h/')]:
            with self.assertRaises(ValueError):tr._request_spec(bad,100)
        with self.assertRaises(ValueError):tr._request_spec(p[0]['url'],rp.ZIP_LIMIT+1)
        with self.assertRaises(RuntimeError):rp.live_entry()
    def test_quarantine_frozen_shapes(self):
        a,m='BTCUSDT','2021-07';r=next(x for x in rp.source_plan() if x['asset']==a and x['month']==m)
        z,c=one_archive(a,m,[3599999,-1000,1000,3599999])
        rows,p=rp.verify_archive(r,z,c);self.assertEqual(len(rows),2);self.assertEqual(p['raw_row_count'],4)
        self.assertEqual([x['reason'] for x in p['quarantined_rows']],['SOURCE_CLOSE_BEFORE_OPEN','SOURCE_EARLY_CLOSE'])
        self.assertEqual(p['quarantined_row_count'],2)
        for offsets in ([3599999,0,3599999],[3599999,3600000,3599999]):
            z,c=one_archive(a,m,offsets)
            with self.assertRaises(ValueError):rp.verify_archive(r,z,c)
    def test_bad_checksum(self):
        r=rp.source_plan()[0];z,c=artificial_zip(r['asset'],r['month'],[0,1,2])
        with self.assertRaises(ValueError):rp.verify_archive(r,z,c+b'x')

class Preparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        meta=Path(os.environ['CPS_METADATA_DIR']);cls.meta=tuple((meta/f).read_bytes() for f in ('original.json','cp142.json','cp164.json'))
        cls.raw={}
        for r in rp.source_plan():
            z,c=artificial_zip(r['asset'],r['month'],range(72))
            zn,cn=rp.names(r);cls.raw[zn]=z;cls.raw[cn]=c
        cls.runid='a'*32;cls.files,cls.manifest=rp.prepare_supplied(cls.raw,cls.meta,run_id=cls.runid)
    def test_exact_private_inventory(self):
        self.assertEqual(len(self.raw),264);self.assertEqual(len(self.files),122)
        self.assertEqual(len(self.manifest['cells']),24);self.assertEqual(self.manifest['status'],'GAPS_REQUIRE_ADJUDICATION')
        self.assertEqual(self.manifest['experiment'],rp.FORMAL_CANDIDATE)
        self.assertFalse(self.manifest['formal_execution_authorized'])
    def test_independent_recompute(self):
        p=sha256(self.files['manifest.json']).hexdigest()
        r=rp.verify_prepared(self.raw,self.meta,self.runid,self.files,p)
        self.assertEqual((r['raw_count'],r['prepared_count']),(264,122))
        altered=self.files|{'quality-diagnostics.json':b'{}'}
        with self.assertRaises(ValueError):rp.verify_prepared(self.raw,self.meta,self.runid,altered,p)
    def test_missing_and_foreign(self):
        bad=dict(self.raw);bad.pop(next(iter(bad)))
        with self.assertRaises(ValueError):rp.prepare_supplied(bad,self.meta,run_id=self.runid)
        with self.assertRaises(ValueError):rp.prepare_supplied(self.raw|{'foreign.zip':b'x'},self.meta,run_id=self.runid)

class MigrationDraft(unittest.TestCase):
    def test_new_scope_roster_pins_not_old(self):
        root=Path(__file__).resolve().parent/'sql_candidate'
        c=(root/'EXPANDED_DEV_CONTROL_CANDIDATE.sql').read_text()
        d=(root/'EXPANDED_DEV_STORAGE_CANDIDATE.sql').read_text()
        from expanded_source import PINS
        self.assertIn(rp.sha(rp.canonical(rp.source_plan())),c)
        self.assertIn(rp.sha(rp.canonical(list(PINS))),c)
        self.assertIn(rp.FORMAL_CANDIDATE,c)
        for x in ('cps_realdev_','d1-002-real-dev/','ASSET-P1-D1-002'):
            self.assertNotIn(x,c+d)
        for token in ('archive_count=132','artifact_count=122','native_count=24','cell_count=48','d1-expanded-001/'):
            self.assertIn(token,d)
        self.assertTrue(all(a in d for a in rp.ASSETS))
        self.assertEqual(c.count('CREATE ROLE '),c.count(' NOLOGIN '))
        self.assertEqual(d.count('CREATE ROLE '),d.count(' NOLOGIN '))
