"""CP175 isolated executor candidate. Shared orchestration; synthetic public entry only.
No acquisition, actual authority, remote storage, candidate lock, VAL or HOLDOUT.
"""
from itertools import product
from decimal import Decimal as D
from expanded_scope import EXPERIMENT,scope,verify_fixture_rows
from expanded_selection import CELLS,GRID,registry,detector_stage,structural_stage,structural_neighbors,structural_edge,StructuralAssessment
from expanded_pipeline import GROUPS,measured_detector_evidence,_measure_detectors,compose_all,dev_references
from expanded_reference import excess
from expanded_diagnostics import support_summary,GROUPS as ECONOMIC_GROUPS
from selection_fixture_gate import structural_fixture_gate
from scored_metrics import replay,single,validate_records
from p1_profiles import canonical_profile_id
from recurrence import family,PAIR
from synthetic_gate import read_spec,SPEC_SHA
from phase_control_d1002 import canonical,digest
from dev_selection_candidate import plain

def verify_cell(key,source):
    rows=source['rows'];w=verify_fixture_rows(rows,'DEV',key,expected_sha256=source['sha256'])
    cov=source['coverage'];islands=validate_records(rows,w)
    if (sum(x['open_time_us']>=w.start_us for x in rows)!=cov['score_kept'] or
        cov['expected']!=(w.end_us-w.start_us)//(rows[0]['interval_end_us']-rows[0]['open_time_us']) or
        cov['missing']!=cov['expected']-cov['score_kept'] or
        sum(v['scored_bars'] for v in cov['islands'].values())!=cov['score_kept'] or
        sum(v['prefix_bars'] for v in cov['islands'].values())!=len(rows)-cov['score_kept'] or
        set(cov['islands'])!={i for i,b in islands}):
        raise ValueError('exposure or island mismatch')
    for iid,b in islands:
        n=sum(x['open_time_us']>=w.start_us for x in b)
        if cov['islands'][iid]!={'scored_bars':n,'prefix_bars':len(b)-n}:raise ValueError('per-island exposure')
    return w

def metric_diagnostics(metric_cells):
    refs=dev_references(metric_cells)
    summary={name:support_summary({c:v[name] for c,v in metric_cells.items()}) for name in refs}
    # In-sample reference residuals only. Not the frozen VAL/HOLDOUT recurrence gate.
    flags=[]
    for c in CELLS:
        for name,m in metric_cells[c].items():
            flag=excess(m.value,m.resolution,refs[name]['reference'],support=m.support)
            flags.append(dict(asset=c[0],block=c[1],metric=name,status=flag))
    repeated={}
    by_cell={}
    for x in flags:
        if x['status']!='ROBUST_EXCESS' or x['metric'] in PAIR:continue
        repeated.setdefault(x['metric'],set()).add(x['asset'])
        by_cell.setdefault((x['asset'],x['block']),set()).add(family(x['metric']))
    return dict(references=refs,support=summary,flags=flags,
        recurrence=dict(purpose='DESCRIPTIVE_IN_SAMPLE_NOT_VALIDATION',
                        repeated_metric={m:sorted(a) for m,a in repeated.items() if len(a)>=2},
                        repeated_cell=[dict(asset=a,block=b,families=sorted(f),economic_group=ECONOMIC_GROUPS[a]) for (a,b),f in sorted(by_cell.items()) if len(f)>=2]))

def measure_structure(spec,tf,method,retained,cells,*,validate_source=verify_cell):
    ds=registry(tf,method);gates=structural_fixture_gate(spec,tf,method,retained)
    expected=set(product(retained,GRID))
    if len(gates)!=len(expected) or {(g['detector'],g['parameters']) for g in gates}!=expected:raise ValueError('incomplete fixture grid')
    assessments=[];edges={};edge_details={};profiles={}
    for d in retained: # bound memory to one detector
        runs={}
        for g in (x for x in gates if x['detector']==d):
            p=g['parameters'];cfg=dict(zip(('q','b','m'),p));pid=canonical_profile_id(method,tf,ds[d],cfg)
            metrics={};hard=False;unresolved=False
            for a,b in CELLS:
                c=(a,b);source=cells[c];w=validate_source((a,tf,b),source)
                r=replay(source['rows'],w,profile_id=pid,detector=ds[d],structural=cfg)
                m=single(source['rows'],r,w)
                if m['counts']['scored_bars']!=source['coverage']['score_kept'] or r['analysis_island_count']!=len(source['coverage']['islands']):raise ValueError('replay exposure')
                hard|=m['hard_blocker'];unresolved|=(m['counts']['scored_bars']==0 or m['regimes']['INDETERMINATE']==m['counts']['scored_bars'])
                metrics[c]=m|{'run_sha256':r['run_sha256']};runs[p,c]=r
            status='REJECTED' if hard or g['gate']!='PASS' else 'INCONCLUSIVE' if unresolved else 'ADMISSIBLE'
            assessments.append(StructuralAssessment(d,p,status,None if g['worst_deadline'] is None else D(g['worst_deadline']),0 if status=='ADMISSIBLE' else None))
            profiles[pid]={'fixture':g,'cells':metrics,'status':status,'diagnostics':metric_diagnostics({c:v['metrics'] for c,v in metrics.items()})}
        for a,b in structural_neighbors():
            e=(d,a,b);edge_details[e]={}
            for c in CELLS:
                edge_details[e][c]=structural_edge(cells[c]['rows'],scope('DEV')[c[0],tf,c[1]],runs[a,c],runs[b,c])
            edges[e]={c:v['observations'] for c,v in edge_details[e].items()}
    return assessments,edges,profiles,edge_details

def _select(spec,cells,validate_source):
    """Internal shared algorithm; future bound entry is not authorized or implemented."""
    if set(cells)!=set(scope('DEV')):raise ValueError('incomplete expanded input scope')
    for k,v in cells.items():validate_source(k,v)
    data={tf:{c:cells[c[0],tf,c[1]] for c in CELLS} for tf in ('4h','1d')}
    detector_results={};groups={};evidence={}
    # Exactly as CP129: all detector groups first, then retained structures.
    for tf,method in GROUPS:
        ev,edges=_measure_detectors(spec,tf,method,data[tf],lambda c,source:validate_source((c[0],tf,c[1]),source))
        if set(ev)!=set(registry(tf,method)) or any(set(x['cells'])!=set(CELLS) for x in ev.values()):raise ValueError('incomplete detector evidence')
        detector_results[tf,method]=detector_stage(tf,method,ev,edges)
        evidence[tf,method]={'detectors':ev,'detector_edges':edges}
    for tf,method in GROUPS:
        d=detector_results[tf,method];r={'scope':EXPERIMENT,'timeframe':tf,'method':method,'detector_stage':d,'candidates':()}
        if d['status']=='NO_ELIGIBLE_CANDIDATES':r['status']='NO_ADMISSIBLE_PROFILE'
        elif d['status']!='DIAGNOSTIC_REPRESENTATIVES':r.update(status='INCONCLUSIVE',reason='DETECTOR_STAGE')
        else:
            roster={'|'.join(k):k for k in registry(tf,method)}
            retained=tuple(roster[k] for k in d['selected'])
            if not 1<=len(retained)<=3 or len(set(retained))!=len(retained):raise ValueError('retained detector roster')
            a,e,p,details=measure_structure(spec,tf,method,retained,data[tf],validate_source=validate_source)
            evidence[tf,method].update(assessments=a,structural_edges=e,edge_details=details,profiles=p)
            s=structural_stage(tf,method,retained,a,e);r['structural_stage']=s
            if s['status']=='DIAGNOSTIC_FRONT':r.update(status='DIAGNOSTIC_PROPOSAL',candidates=s['selected'])
            elif s['status']=='NO_ADMISSIBLE_PROFILE':r['status']=s['status']
            else:r.update(status='INCONCLUSIVE',reason='STRUCTURAL_STAGE')
        groups[tf,method]=r
    return compose_all(groups),groups,evidence

def select(spec,cells):
    return _select(spec,cells,verify_cell)

def result(spec,cells,context):
    selection,groups,evidence=select(spec,cells)
    body=plain(dict(experiment=EXPERIMENT,mode='SYNTHETIC_ONLY',phase='DEV',fixture_spec_sha256=SPEC_SHA,
                    formal_execution_authorized=False,candidate_lock=None,review_status='NOT_AUTHORIZED',
                    admission=context,selection=selection,groups=groups,evidence=evidence))
    return body|{'result_sha256':digest(body)}

def live_entry(*a,**k):raise RuntimeError('FORMAL_DEV_DISABLED')
