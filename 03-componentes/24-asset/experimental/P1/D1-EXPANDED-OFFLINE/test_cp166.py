import copy,os,unittest,io
from decimal import Decimal as D
from itertools import product
from expanded_scope import *
import expanded_source as src
import expanded_preparation as prep
import expanded_diagnostics as diag
import expanded_review_bundle as rev
from test_source_expanded import artificial_zip
from expanded_pipeline import fixture_cells
from scored_metrics import replay,Metric
from expanded_selection import registry,detector_cell
from p1_profiles import canonical_profile_id
from synthetic_gate import read_spec

class Diagnostics(unittest.TestCase):
    def test_tied_ranks_and_correlations(self):
        self.assertEqual(diag.ranks([2,1,1,3]),[3,1.5,1.5,4])
        self.assertAlmostEqual(diag.pearson([1,2,3],[3,2,1])[0],-1.)
        self.assertEqual(diag.pearson([1,1,1],[1,2,3]),(None,'ZERO_VARIANCE'))
        self.assertEqual(diag.pearson([1],[2]),(None,'INSUFFICIENT_ALIGNED_RETURNS'))
    def test_support_blocks_and_missing(self):
        met=Metric(D('1'),1,10,D('.1'),'VALID','OK','UPPER')
        v=diag.support_summary({(a,'C1'):met for a in ASSETS[:8]})
        self.assertEqual(v['blocks']['C1']['aggregate_median'],D(1))
        self.assertIsNone(v['blocks']['C2']['aggregate_median'])
        self.assertEqual(v['all']['status_counts'],{'MISSING':16,'VALID':8})
        self.assertIsNone(v['leave_one_asset_out'][ASSETS[0]]['aggregate_median'])
        self.assertIsNone(v['leave_one_block_out']['C1']['aggregate_median'])
    def test_return_does_not_bridge_or_use_prefix(self):
        p=next(x for x in src.plan('DEV') if x['asset']==ASSETS[0] and x['segment']=='C1')
        start=p['start_us']
        def b(i,v,island):return dict(open_time_us=start+i*DAY,close=str(v),analysis_island_id=island)
        cell={'manifest':{'plan':p},'derived':{'1d':{'analytical':[b(-1,10,'I1'),b(0,11,'I1'),b(1,12,'I1'),b(3,14,'I2'),b(4,15,'I2')]}}}
        r=diag.daily_returns(cell);self.assertEqual(set(r),{start+DAY,start+4*DAY})

class Preparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archives={(a,m):artificial_zip(a,m,list(range(48))+list(range(72,96))) for a,m in src.archive_keys()}
        cls.receipt,cls.cells=prep.prepare(cls.archives)
    def test_gap_receipt_no_admission(self):
        r=self.receipt
        self.assertEqual(len(r['cells']),24)
        self.assertEqual(r['status'],'GAPS_REQUIRE_ADJUDICATION')
        self.assertTrue(all(x['timeframes']['1d']['density_support']=='INCONCLUSIVE' for x in r['cells']))
        with self.assertRaisesRegex(ValueError,'unadjudicated'):prep.admit(r,self.cells,r['receipt_sha256'])
    def test_missing_archive_and_authority(self):
        a=dict(self.archives);a.pop(next(iter(a)))
        with self.assertRaises(ValueError):prep.prepare(a)
        with self.assertRaises(RuntimeError):prep.formal_entry()
    def test_mutation_receipt_and_derived(self):
        with self.assertRaises(ValueError):prep.admit(self.receipt,self.cells,'0'*64)
        cells=dict(self.cells);k=next(iter(cells));x=copy.deepcopy(cells[k]);x['derived']['1d']['analytical'][0]['close']='99';cells[k]=x
        with self.assertRaises(ValueError):prep.compose(cells)
    def test_liquidity_separates_absence_zero(self):
        v=diag.coverage_liquidity(next(iter(self.cells.values())))
        self.assertGreater(v['missing_native'],0)
        self.assertEqual(v['zero_volume_n'],0);self.assertEqual(v['zero_trades_fraction'],0)
        self.assertIsNone(next(x for x in v['daily'] if not x['complete'])['quote_volume_usdt'])
        self.assertEqual(v['hourly_trade_count']['median'],D(1))
    def test_correlation_matrix(self):
        r=diag.dependence(self.cells)
        for b in BLOCKS:
            self.assertEqual(len(r['blocks'][b]),66)
            self.assertTrue(all(x['missing_aligned']>0 and x['pearson'] is None for x in r['blocks'][b]))
    def test_overlap_provenance(self):
        from expanded_source import canonical,sha
        cells=dict(self.cells);k=(ASSETS[0],'C2');x=copy.deepcopy(cells[k]);m=x['manifest']
        m['provenance'][0]['archive_sha256']='0'*64
        m['manifest_sha256']=sha(canonical({k:v for k,v in m.items() if k!='manifest_sha256'}));cells[k]=x
        with self.assertRaisesRegex(ValueError,'overlapping archive'):prep.compose(cells)

class FullMatrix(unittest.TestCase):
    def test_complete_admission_and_single_replay(self):
        archives={(a,m):artificial_zip(a,m,range((src.bounds(m)[1]-src.bounds(m)[0])//src.HOUR)) for a,m in src.archive_keys()}
        receipt,cells=prep.prepare(archives)
        self.assertEqual(receipt['unique_native'],95904)
        self.assertEqual(receipt['status'],'SYNTHETIC_COMPLETE')
        admitted=prep.admit(receipt,cells,receipt['receipt_sha256'])
        self.assertEqual(set(admitted),set(scope('DEV')))
        for tf,n in [('1d',2916),('4h',17496)]:
            self.assertEqual(sum(v['coverage']['score_kept'] for k,v in admitted.items() if k[1]==tf),n)
            k=(ASSETS[0],tf,'C1');v=admitted[k];w=verify_fixture_rows(v['rows'],'DEV',k,expected_sha256=v['sha256'])
            cfg=next(iter(registry(tf,'M2').values()))
            self.assertEqual(detector_cell(v['rows'],w,cfg)['counts']['scored_bars'],v['coverage']['score_kept'])

class R1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=read_spec(os.environ['CPS_FIXTURE_SPEC'])
        cls.inputs={}
        for tf in TF_US:
            c=fixture_cells(spec,tf)
            for a,b in CELLS:
                src=c[a,b];k=(a,tf,b);w=scope('DEV')[k]
                # Only one group per TF has artificial known profiles, others
                # correctly report no eligible case without manufacturing a fill.
                if a==ORIGINAL[0]:
                    configs=list(registry(tf,'M2').values())[:2];structural={'q':'0.25','b':'0','m':'2'}
                    runs={canonical_profile_id('M2',tf,d,structural):replay(src['rows'],w,profile_id=canonical_profile_id('M2',tf,d,structural),detector=d,structural=structural) for d in configs}
                else:runs={}
                cls.inputs[k]={'source':src,'runs':runs}
        cls.bundle,cls.pages=rev.compose(cls.inputs)
    def test_actual_bundle_and_render(self):
        x,p=self.bundle,self.pages
        self.assertTrue(p,'fixture must provide eligible diagnostic')
        self.assertLessEqual(len(p),2)
        blob=rev.render(x,p,x['bundle_sha256']);self.assertTrue(blob.startswith(b'%PDF'))
        self.assertTrue(all(pid not in str(page) for page in p for item in self.inputs.values() for pid in item['runs']))
    def test_answers_bound_and_semicolon(self):
        x,p=self.bundle,self.pages;sha=x['bundle_sha256']
        txt='caso;Q1;Q2;Q3;Q4;Q5;Q6;Q7;Nota\n'+''.join(f'{r["case"]};YES;YES;YES;YES;YES;YES;INDETERMINATE;"nota;teste"\n' for r in p)
        result=rev.parse_answers(txt,x,p,sha);self.assertEqual(len(result['answers']),len(p));self.assertEqual(result['answers'][0]['Nota'],'nota;teste')
        for t in (txt.replace('YES','MAYBE',1),txt+txt.splitlines()[1]+'\n','caso;Q1;Q2;Q3;Q4;Q5;Q6;Q7;Nota\n'):
            with self.assertRaises(ValueError):rev.parse_answers(t,x,p,sha)
        with self.assertRaises(ValueError):rev.render(x,p,'0'*64)
    def test_no_profiles(self):
        inputs={k:x|{'runs':{}} for k,x in self.inputs.items()}
        b,p=rev.compose(inputs)
        self.assertEqual(p,[]);self.assertIsNone(rev.render(b,p,b['bundle_sha256']))
        self.assertTrue(all(x['status']=='NO_ELIGIBLE_CASE' for x in b['manifest']['cases']))
