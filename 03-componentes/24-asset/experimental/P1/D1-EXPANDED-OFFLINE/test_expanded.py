import unittest,copy
from dataclasses import replace
from decimal import Decimal as D
from itertools import product
from expanded_scope import *
import expanded_selection as sel
import expanded_reference as ref
import expanded_pipeline as pipe
import expanded_review as review
import selection_adapters as old
import robust_reference as oldref
from d1_swings import volatility_normalized_reversal,assert_swing_invariants
from d1_runner import run_profile
from review_sampler import ReviewWindow,CONTEXT
from scored_metrics import replay,single

def bars(tf,vals,start,island='I1'):
    step=TF_US[tf]
    return [dict(instrument='SYNTHETIC_ONLY',timeframe=tf,analysis_island_id=island,
                 open=str(c),high=str(h),low=str(l),close=str(c),open_time_us=start+i*step,
                 interval_end_us=start+(i+1)*step) for i,(h,l,c) in enumerate(vals)]

class Scope(unittest.TestCase):
    def test_matrix(self):
        self.assertEqual(len(scope("DEV")),48);self.assertEqual(len(CELLS),24)
        p=plan();self.assertEqual(sum(x['expected_scored_bars'] for x in p if x['timeframe']=='1d'),2916)
        self.assertEqual(sum(x['expected_scored_bars'] for x in p if x['timeframe']=='4h'),17496)
        self.assertEqual(len(set((x['asset'],x['segment'],x['timeframe']) for x in p)),48)
        self.assertEqual({x['earliest_prefix_us'] for x in p},{utc_us('2021-04-02'),utc_us('2021-08-03')})
    def test_scope_denied(self):
        for phase in ('VAL','HOLDOUT','dev'):
            with self.subTest(phase=phase),self.assertRaises(ValueError):scope(phase)
        with self.assertRaises(RuntimeError):formal_entry()
    def test_manifest_digest(self):
        m=manifest('1'*64,'2'*64);self.assertEqual(validate_manifest(m,code_sha256='1'*64,fixture_sha256='2'*64),m)
        for field,value in [('experiment','ASSET-P1-D1-002'),('mode','REAL'),('formal_execution_authorized',True),('cells',m['cells'][:-1]),('sha256','3'*64)]:
            with self.subTest(field=field),self.assertRaises(ValueError):validate_manifest(m|{field:value},code_sha256='1'*64,fixture_sha256='2'*64)
    def test_row_scope(self):
        k=('BNBUSDT','4h','C1');w=scope('DEV')[k];r=bars('4h',[(101,99,100)]*20,w.start_us)
        self.assertEqual(verify_fixture_rows(r,'DEV',k,expected_sha256=fixture_digest(k,r)),w)
        for changed,key,phase,sha in [(r,('BNBUSDT','4h','2021H1'),'DEV',fixture_digest(k,r)),(r,('ADAUSDT','4h','C1'),'DEV',fixture_digest(k,r)),(r,k,'VAL',fixture_digest(k,r)),(r,k,'DEV','0'*64),([r[0]|{'instrument':'BNBUSDT'}],k,'DEV',digest([r[0]|{'instrument':'BNBUSDT'}])),(bars('4h',[(101,99,100)],w.end_us),k,'DEV',None),([],k,'DEV',digest([]))]:
            with self.assertRaises(ValueError):verify_fixture_rows(changed,phase,key,expected_sha256=sha or fixture_digest(key,changed))
    def test_grid(self):
        for tf,m in product(TF_US,('M1','M2','M3')):
            self.assertEqual(sel.registry(tf,m),old.registry(tf,m))
        self.assertEqual(sum(len(sel.registry(tf,m)) for tf,m in product(TF_US,('M1','M2','M3'))),114)
        self.assertEqual(sel.GRID,old.GRID);self.assertEqual(len(sel.GRID),18)
        self.assertEqual(sel.structural_neighbors(),old.structural_neighbors())
    def test_cross_scope(self):
        with self.assertRaises(ValueError):sel.aggregate_metric({('BNBUSDT','2021H1'):D(1)})
        with self.assertRaises(ValueError):old.aggregate_metric({('BNBUSDT','C1'):D(1)})
    def test_incomplete_composition(self):
        self.assertEqual(pipe.compose_all({})['status'],'INCONCLUSIVE')
        with self.assertRaises(ValueError):pipe.dev_references({c:{} for c in CELLS[:-1]})

class Support(unittest.TestCase):
    def test_min8_and3(self):
        self.assertIsNone(sel.aggregate_metric({c:D(1) for c in CELLS[:7]})['value'])
        d=sel.aggregate_metric({c:D(i) for i,c in enumerate(CELLS[:8])})
        self.assertEqual((d['value'],d['n'],d['assets']),(D('3.5'),8,4))
        self.assertEqual(len(d['missing']),16)
        self.assertIsNone(sel.aggregate_metric({c:D(1) for c in CELLS[:4]})['value'])
    def test_reference_12_folds(self):
        result=ref.reference([ref.Cell(a,b,D(i),'VALID') for i,(a,b) in enumerate(CELLS)],direction='UPPER')
        self.assertEqual(result['status'],'VALID');self.assertEqual(set(result['folds']),set(ASSETS));self.assertTrue(all(x['n']==22 for x in result['folds'].values()))
    def test_reference_7(self):
        result=ref.reference([ref.Cell(a,b,D(1),'VALID') for a,b in CELLS[:7]],direction='UPPER')
        self.assertEqual(result['status'],'LIMITED_REFERENCE')
    def test_reference_duplicate(self):
        c=ref.Cell(ASSETS[0],BLOCKS[0],D(1),'VALID')
        with self.assertRaises(ValueError):ref.reference([c,c],direction='UPPER')
    def test_na24(self):
        x=(sel.Observation(D(0),'VALID'),sel.Observation(None,'NA'),sel.Observation(None,'NA'))
        rows={c:x for c in CELLS};self.assertEqual([a['status'] for a in sel.aggregate_structural_edge(rows)],['VALID','NA','NA'])
        rows.pop(CELLS[-1]);self.assertEqual([a['status'] for a in sel.aggregate_structural_edge(rows)],['VALID','INCONCLUSIVE','INCONCLUSIVE'])
    def test_mixed_support(self):
        x=(sel.Observation(D(0),'VALID'),sel.Observation(None,'NA'),sel.Observation(None,'INCONCLUSIVE'))
        rows={c:x for c in CELLS};rows[CELLS[0]]=(x[0],sel.Observation(D(0),'VALID'),x[2])
        self.assertEqual([a['status'] for a in sel.aggregate_structural_edge(rows)],['VALID','INCONCLUSIVE','INCONCLUSIVE'])
    def test_old_equivalence(self):
        a=sel.aggregate_metric({c:D(i) for i,c in enumerate(CELLS[:8])})
        b=old.aggregate_metric({c:D(i) for i,c in enumerate(old.CELLS[::2][:8])})
        self.assertEqual((a['value'],a['n']), (b['value'],b['n']))
    def test_detector_stage_partial(self):
        for tf,m in product(TF_US,('M1','M2','M3')):
            self.assertEqual(sel.detector_stage(tf,m,{}, {})['status'],'INCONCLUSIVE')

class Review(unittest.TestCase):
    def setup_groups(self):
        return {(a,t):((),{'profile':'P01','second':'P02'}) for a,t in product(ASSETS,TF_US)}
    def window(self,asset,tf,seg,v,pair=True):
        w=scope('DEV')[asset,tf,seg];n=CONTEXT[tf];f=w.start_us+TF_US[tf]
        return ReviewWindow(seg,'I1',f-n*TF_US[tf],f,n,('P01','P02'),(('P01','P02',D(v)),) if pair else (),() if pair else (('P01',D(v)),))
    def test_empty(self):
        m=review.sample(self.setup_groups());self.assertEqual(len(m['cases']),8);self.assertTrue(all(x['status']=='NO_ELIGIBLE_CASE' for x in m['cases']))
        self.assertEqual(len(review.answer_template(m).splitlines()),1)
    def test_strata(self):
        g=self.setup_groups()
        for tf in TF_US:
            for a in ASSETS:
                g[a,tf]=((self.window(a,tf,'C1','0.9'),self.window(a,tf,'C2','0.6')),g[a,tf][1])
        m=review.sample(g);self.assertEqual(m,review.sample(dict(reversed(list(g.items())))))
        self.assertEqual(len(review.answer_template(m).splitlines()),9)
        for tf,label in product(TF_US,('ORIGINAL','NEW')):
            cases=[c for c in m['cases'] if c['timeframe']==tf and c['stratum']==label]
            self.assertEqual(len({c['asset'] for c in cases}),2)
            self.assertEqual({c['window']['segment'] for c in cases},{'C1','C2'})
    def test_priority_and_no_fill(self):
        g=self.setup_groups();t='1d'
        for a,seg,v,pair in [(ORIGINAL[0],'C1','0.2',True),(ORIGINAL[1],'C2','20',False)]:
            g[a,t]=((self.window(a,t,seg,v,pair),),g[a,t][1])
        m=review.sample(g);c=[x for x in m['cases'] if x['status']=='SELECTED']
        self.assertEqual([x['diagnostic'] for x in c],['MAX_BASE_DISAGREEMENT','MAX_DELAY_P90'])
        self.assertEqual(len(c),2)
    def test_bad_window(self):
        g=self.setup_groups();k=(ASSETS[0],'1d');w=self.window(*k,'C1','0.7')
        g[k]=((replace(w,segment='2021H1'),),g[k][1])
        with self.assertRaises(ValueError):review.sample(g)

class Bootstrap(unittest.TestCase):
    def test_long_ambiguous_and_release(self):
        for tf,est,sign in product(TF_US,('WILDER_ATR','MEDIAN_TR'),(-1,1)):
            vals=[(101,99,100)]*14+[(120,80,100)]+[(101,99,100)]*64
            release=len(vals);v=119 if sign==1 else 81
            vals += [(v+1,v-1,v),(101,99,100),(v+1,v-1,v)]
            r=bars(tf,vals,utc_us('2021-07-01'))
            def detect(b):return volatility_normalized_reversal(b,estimator=est,window=14,multiplier='1.0')
            full=detect(r);assert_swing_invariants(full.swings)
            self.assertEqual(full.swings[0].confirmation_index,release)
            self.assertEqual(full.swings[0].kind,'LOW' if sign==1 else 'HIGH')
            self.assertGreaterEqual(len(full.swings),2)
            self.assertEqual([a['bar_index'] for a in full.anomalies if a['type']=='AMBIGUOUS_BOOTSTRAP'],list(range(14,release)))
            for i in range(1,len(r)+1):
                self.assertEqual(detect(r[:i]).swings,tuple(s for s in full.swings if s.confirmation_index<i))
    def test_no_init_and_gap_reset(self):
        for tf,est in product(TF_US,('WILDER_ATR','MEDIAN_TR')):
            d=dict(method='M3',estimator=est,window='14',multiplier='1.0');cfg=dict(q='0.25',b='0',m='2')
            start=utc_us('2021-07-01')
            first=bars(tf,[(101,99,100)]*14+[(120,80,100)]+[(101,99,100)]*45,start)
            second=bars(tf,[(120,118,119)]*13,first[-1]['interval_end_us']+TF_US[tf],'I2')
            res=run_profile(first+second,profile_id='test',detector=d,structural=cfg)
            self.assertEqual(len(res['islands']),2);self.assertTrue(all(not i['swings'] for i in res['islands']))
    def test_single_cell_replay_same(self):
        w=scope('DEV')[ASSETS[0],'4h','C1']
        rows=bars('4h',[(101,99,100)]*90+[(120,80,100)]+[(102,98,100)]*500,w.start_us)
        d=dict(method='M3',estimator='WILDER_ATR',window='14',multiplier='1.0')
        self.assertEqual(sel.detector_cell(rows,w,d),old.detector_cell(rows,w,d))

class Integration(unittest.TestCase):
    def test_measure_all_24_cells(self):
        import os
        from synthetic_gate import read_spec
        spec=read_spec(os.environ["CPS_FIXTURE_SPEC"])
        for tf in TF_US:
            cells=pipe.fixture_cells(spec,tf)
            self.assertEqual(set(cells),set(CELLS))
            evidence,edges=pipe.measured_detector_evidence(spec,tf,"M2",cells)
            self.assertEqual(set(evidence),set(sel.registry(tf,"M2")))
            self.assertEqual(edges,{})
            self.assertTrue(all(set(x["cells"])==set(CELLS) for x in evidence.values()))
            with self.assertRaises(ValueError):pipe.measured_detector_evidence(spec,tf,"M2",dict(list(cells.items())[:-1]))
    def test_measured_structure_matrix(self):
        import os
        from synthetic_gate import read_spec
        spec=read_spec(os.environ["CPS_FIXTURE_SPEC"])
        for tf in TF_US:
            cells=pipe.fixture_cells(spec,tf)
            d=next(iter(sel.registry(tf,"M2")))
            assessments,edges=pipe.measured_structure(spec,tf,"M2",(d,),cells)
            self.assertEqual(len(assessments),18)
            self.assertEqual(len(edges),33)
            self.assertTrue(all(set(v)==set(CELLS) for v in edges.values()))
            self.assertEqual(sel.structural_stage(tf,"M2",(d,),assessments,edges)["status"],"INCONCLUSIVE")
    def test_structural_applicability(self):
        tf="1d";method="M2";d=next(iter(sel.registry(tf,method)))
        assessments=[sel.StructuralAssessment(d,p,"ADMISSIBLE",D(1),0) for p in sel.GRID]
        obs=(sel.Observation(D(0),"VALID"),sel.Observation(None,"NA"),sel.Observation(None,"NA"))
        edges={(d,a,b):{c:obs for c in CELLS} for a,b in sel.structural_neighbors()}
        r=sel.structural_stage(tf,method,(d,),assessments,edges)
        self.assertEqual(set(r["excluded_na"]),set(sel.STRUCTURAL_COMPONENTS[1:]))
        edges[next(iter(edges))].pop(CELLS[-1])
        r=sel.structural_stage(tf,method,(d,),assessments,edges)
        self.assertEqual(r["reason"],"INSUFFICIENT_OR_MIXED_APPLICABILITY")
        self.assertFalse(r["selected"])
    def test_review_hash_rejection(self):
        m=review.sample(Review().setup_groups())
        m["cases"][0]["status"]="SELECTED"
        with self.assertRaises(ValueError):review.answer_template(m)

if __name__=='__main__':unittest.main(verbosity=2)
