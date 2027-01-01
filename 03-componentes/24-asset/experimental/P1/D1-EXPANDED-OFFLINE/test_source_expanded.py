import unittest,io,zipfile,hashlib,os
from pathlib import Path
import expanded_source as src
from expanded_scope import *
from scored_metrics import validate_records

def artificial_zip(asset,month,indices):
    start,end=src.bounds(month);name=f"{asset}-1h-{month}"
    lines=[]
    for i in indices:
        t=(start+i*src.HOUR)//1000
        lines.append(f"{t},100,101,99,100,1,{t+3599999},100,1,0,0,0\n")
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w') as z:z.writestr(name+'.csv',''.join(lines))
    data=f.getvalue();return data,(hashlib.sha256(data).hexdigest()+"  "+name+".zip\n").encode()

class Source(unittest.TestCase):
    def test_archive_matrix(self):
        self.assertEqual(len(src.plan("DEV")),24);self.assertEqual(len(src.archive_keys()),132)
        self.assertEqual({a for a,m in src.archive_keys()},set(ASSETS))
        self.assertEqual({m for a,m in src.archive_keys()},{f'2021-{m:02}' for m in range(4,13)}|{'2022-01','2022-02'})
        with self.assertRaises(src.ContractError):src.plan('VAL')
        with self.assertRaises(src.ContractError):src.formal_acquisition()
    def test_metadata(self):
        p=Path(os.environ['CPS_METADATA_DIR'])
        raw=[(p/f'{k}.json').read_bytes() for k in ('original','cp142','cp164')]
        self.assertEqual(src.validate_eligibility(*raw)['unique_archives'],132)
        with self.assertRaises(src.ContractError):src.validate_eligibility(raw[0],raw[1],raw[2]+b' ')
    def test_synthetic_zip_checks(self):
        a,m='BNBUSDT','2021-07';z,c=artificial_zip(a,m,[0,1,2,3])
        rows,p=src.parse_archive(a,m,z,c);self.assertEqual(len(rows),4)
        for asset,month,b,h in [('BTCUSDT',m,z,c),(a,'2021-03',z,c),(a,m,z,c+b'x'),(a,m,z+b'x',c)]:
            with self.assertRaises(src.ContractError):src.parse_archive(asset,month,b,h)
    def test_gaps_and_reset(self):
        a,m='BNBUSDT','2021-07';start,_=src.bounds(m)
        z,c=artificial_zip(a,m,list(range(24))+list(range(48,72)))
        rows,_=src.parse_archive(a,m,z,c)
        for t in TF_US:
            x=src.derive_window(a,start,start+72*src.HOUR,rows,t,dataset_version=EXPERIMENT+'-SYNTHETIC')
            self.assertEqual(x['status'],'GAPS_REQUIRE_ADJUDICATION');self.assertEqual(len(x['missing_native_open_times_us']),24)
            self.assertEqual(len({r['analysis_island_id'] for r in x['analytical']}),2)
            self.assertEqual(len(x['analytical']),48*src.HOUR//TF_US[t])
    def test_source_cell_identity(self):
        a='BNBUSDT';p=next(x for x in src.plan('DEV') if x['asset']==a and x['segment']=='C1')
        archives={r['month']:artificial_zip(a,r['month'],[0,1,2,3]) for r in p['archives']}
        x=src.fixture_cell('DEV',a,'C1',archives)
        self.assertEqual(x['manifest']['experiment'],EXPERIMENT)
        self.assertTrue(x['manifest']['missing_native_open_times_us'])
        with self.assertRaises(src.ContractError):src.fixture_cell('DEV',a,'C2',archives)
