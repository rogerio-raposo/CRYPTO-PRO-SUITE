import copy,gzip,tempfile,unittest,sqlite3
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timezone
from dev_analytical_candidate import *


def artifact(rows,path):
    raw=b''.join(canonical(x) for x in rows);b=gzip.compress(raw,mtime=0)
    return {'path':path,'canonical_sha256':sha(raw),'stored_sha256':sha(b),'stored_bytes':len(b),'rows':len(rows)},b

def fixture():
    cells=[];gs={};blobs={}
    for (a,tf,s),w in scope('DEV').items():
        prefix=w.start_us-90*DAY;step=TF_US[tf];version=f'FIXTURE-{a}-{s}'
        # Artificial gap in each prefix and score region; a flat series for
        # deterministic missing support (not a market claim).
        gaps=[prefix+2*DAY+H,w.start_us+DAY+H];g=gs.setdefault((a,s),{'asset':a,'segment':s,'missing':[{'utc':datetime.fromtimestamp(t/1e6,timezone.utc).strftime('%Y-%m-%d %H:%M'),'region':'score' if t>=w.start_us else 'prefix','reason':'ARTIFICIAL_ABSENCE'} for t in gaps],'coverage':{}})
        audit=[];analytical=[];last=None;island=0
        for t in range(prefix,w.end_us,step):
            miss=[x for x in gaps if t<=x<t+step]
            r={'instrument':'SYNTHETIC_ONLY','dataset_version':version,'timeframe':tf,'open_time_us':t,'interval_end_us':t+step,'complete':not miss,'missing_native_open_times_us':miss,'observed_native_bars':step//H-len(miss),'open':'100','high':'100','low':'100','close':'100','volume':'1','quote_volume':'100','trade_count':1,'data_quality_flags':['MISSING_INTERVAL'] if miss else [],'data_origin':'DERIVED','venue':'SYNTHETIC_ONLY','market_type':'spot','source_timeframe':'1h'}
            audit.append(r)
            if miss:continue
            if last is None or t!=last+step:island+=1
            analytical.append(r|{'analysis_island_id':f'{version}-{tf}-I{island:03d}'});last=t
        n=(w.end_us-w.start_us)//step;cov={'prefix_lost':1,'score_lost':1,'score_expected':n,'score_kept':n-1};g['coverage'][tf]=cov
        c={'asset':a,'timeframe':tf,'segment':s,'prefix_start_us':prefix,'start_us':w.start_us,'end_us':w.end_us,'dataset_version':version,'missing_sha256':sha(canonical(gaps)),'missing_native':2,'missing_scored':1,'coverage':cov,'disposition':'ADMISSIBLE_COMPLETE_BUCKETS_ONLY'}
        for name,rows in [('audit',audit),('analytical',analytical)]:
            path=f'{a}-{s}-{tf}-{name}.jsonl.gz';c[name],blobs[path]=artifact(rows,path)
        cells.append(c)
    return {'mode':'SYNTHETIC_ONLY','experiment':EXPERIMENT,'phase':'DEV','formal_execution_authorized':False,'identity':'FIXTURE-CP91','cells':cells,'gap_lists':list(gs.values())},blobs

class TestCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m,cls.blobs=fixture()
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.ledger=FixtureLedger(Path(self.tmp.name)/'claims.sqlite');self.calls=[]
    def read(self,path):self.calls.append(path);return self.blobs[path]
    def execute(self,m=None,read=None,pin=None):
        m=self.m if m is None else m;raw=canonical(m)
        return replay_fixture(raw,pin or sha(raw),'FIXTURE-CP91',self.ledger,read or self.read)
    def test_positive_all_cells_and_replay(self):
        r=self.execute();self.assertEqual(len(r['cells']),32);self.assertEqual(len(self.calls),64);self.assertTrue(all(x['islands']==3 and x['counts']['unobserved_scored_bars']==1 for x in r['cells']));self.assertTrue(all(x['support']['ConfirmationDelayP90']=='NA' and not x['hard_blocker'] for x in r['cells']));self.assertFalse(r['formal_execution_authorized']);self.assertIsNone(r['candidate_lock'])
        with self.assertRaises(CandidateError):self.execute()
        self.assertEqual(len(self.calls),64)
        with sqlite3.connect(self.ledger.path) as db:self.assertEqual(db.execute('SELECT status,result FROM claims').fetchone(),('COMPLETE',sha(canonical(r))))
    def test_scope_and_pin_fail_before_read(self):
        for field,value in [('phase','VAL'),('phase','HOLDOUT'),('mode','REAL_DEV_PREPARATION_ONLY'),('formal_execution_authorized',True),('identity','OTHER')]:
            with self.subTest(field=field,value=value),self.assertRaises(CandidateError):self.execute(self.m|{field:value})
        with self.assertRaises(CandidateError):self.execute(pin='0'*64)
        with self.assertRaises(CandidateError):self.execute(self.m|{'cells':self.m['cells'][:-1]})
        self.assertFalse(self.calls)
    def test_wrong_cell_gap_before_read(self):
        m=copy.deepcopy(self.m);m['cells'][0]['missing_sha256']='0'*64
        with self.assertRaises(CandidateError):self.execute(m)
        self.assertFalse(self.calls)
    def test_corrupt_final_artifact_blocks_all_replay_and_consumes(self):
        last=sorted(self.m['cells'],key=key)[-1]['analytical']['path']
        def corrupt(p):return self.read(p)+(b'X' if p==last else b'')
        with patch('dev_analytical_candidate.replay',side_effect=AssertionError('early replay')):
            with self.assertRaises(CandidateError):self.execute(read=corrupt)
        self.assertEqual(len(self.calls),64)
        with self.assertRaises(CandidateError):self.execute()
        with sqlite3.connect(self.ledger.path) as db:self.assertEqual(db.execute('SELECT status,result FROM claims').fetchone(),('CLAIMED',None))
    def test_rehashed_false_island_is_rejected(self):
        c=self.m['cells'][0];g=next(v for v in self.m['gap_lists'] if (v['asset'],v['segment'])==(c['asset'],c['segment']))
        a,b=(rows_from_blob(self.blobs[c[n]['path']],c[n]) for n in ('audit','analytical'))
        b=[x|{'analysis_island_id':'pretend-one'} for x in b]
        with self.assertRaises(CandidateError):validate_fixture_cell(c,g,a,b)
    def test_rehashed_non_synthetic_candle_denied(self):
        c=self.m['cells'][0];g=next(v for v in self.m['gap_lists'] if (v['asset'],v['segment'])==(c['asset'],c['segment']))
        a,b=(rows_from_blob(self.blobs[c[n]['path']],c[n]) for n in ('audit','analytical'))
        a[0]['instrument']='BTCUSDT'
        with self.assertRaises(CandidateError):validate_fixture_cell(c,g,a,b)
    def test_formal_entry_never_reads(self):
        with self.assertRaises(CandidateError):formal_entry(self.read)
        self.assertFalse(self.calls)
    def test_wrong_real_metadata_pins(self):
        with self.assertRaises(CandidateError):verify_real_metadata(b'{}',b'{}',b'{}',b'{}',anchor=ANCHOR)
        with self.assertRaises(CandidateError):verify_real_metadata(b'{}',b'{}',b'{}',b'{}',anchor='0'*40)

if __name__=='__main__':unittest.main()
