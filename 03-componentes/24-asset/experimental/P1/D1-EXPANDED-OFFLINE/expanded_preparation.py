"""In-memory synthetic-only source composition. No transport, secrets or formal authority.

A receipt is a local integrity record, not signed authorization; trusted expected
digest must be supplied by the independent consumer in rehearsal.
"""
from expanded_scope import EXPERIMENT,CELLS,scope,fixture_digest
from expanded_source import archive_keys,plan,fixture_cell,sha,canonical,jsonl,derive_window
from expanded_diagnostics import coverage_liquidity,dependence

def identity():
    return dict(experiment=EXPERIMENT,mode='SYNTHETIC_ONLY',phase='DEV',formal_execution_authorized=False,
                namespace='OFFLINE_FIXTURE_ONLY_NOT_RESULT')

def prepare(archives):
    if set(archives)!=archive_keys():raise ValueError('incomplete or foreign archive matrix')
    cells={}
    for p in plan('DEV'):
        a,b=p['asset'],p['segment']
        cells[a,b]=fixture_cell('DEV',a,b,{r['month']:archives[a,r['month']] for r in p['archives']})
    return compose(cells),cells

def compose(cells):
    if set(cells)!=set(CELLS):raise ValueError('incomplete or foreign cell matrix')
    declarations=[];native_seen={};provenance_seen={};diagnostics=[]
    plans={(p['asset'],p['segment']):p for p in plan('DEV')}
    for key in CELLS:
        x=cells[key];m=x['manifest'];p=plans[key]
        if m['plan']!=p or m['experiment']!=EXPERIMENT or m['mode']!='SYNTHETIC_ONLY' or m['manifest_sha256']!=sha(canonical({k:v for k,v in m.items() if k!='manifest_sha256'})):
            raise ValueError('cell manifest scope/hash')
        if sha(jsonl(x['native']))!=m['native_sha256']:raise ValueError('native digest')
        provenance=m['provenance']
        if [(r['asset'],r['month'],r['source_timestamp_unit']) for r in provenance]!=[(key[0],r['month'],r['unit']) for r in p['archives']]:raise ValueError('archive provenance scope')
        for r in provenance:
            k=(r['asset'],r['month'])
            if k in provenance_seen and provenance_seen[k]!=r:raise ValueError('overlapping archive provenance mismatch')
            provenance_seen[k]=r
        version=f"{EXPERIMENT}-DEV-{key[0]}-{key[1]}-REHEARSAL"
        for row in x['native']:
            if row['dataset_version']!=version:raise ValueError('dataset version')
            k=(key[0],row['open_time_us']);v={f:z for f,z in row.items() if f!='dataset_version'}
            if k in native_seen and native_seen[k]!=v:raise ValueError('overlapping prefix mismatch')
            native_seen[k]=v
        for tf in ('4h','1d'):
            d=derive_window(key[0],p['prefix_start_us'],p['end_us'],x['native'],tf,dataset_version=version)
            if d!=x['derived'][tf] or m['derived'][tf]!={k:d[k] for k in ('audit_sha256','analytical_sha256','status')} or d['missing_native_open_times_us']!=m['missing_native_open_times_us']:
                raise ValueError('derived/gap reconciliation')
        qa=coverage_liquidity(x);diagnostics.append(qa)
        declarations.append({'asset':key[0],'block':key[1],'manifest_sha256':m['manifest_sha256'],
                             'status':'GAPS_REQUIRE_ADJUDICATION' if m['missing_native_open_times_us'] else 'COMPLETE',
                             'timeframes':qa['timeframes']})
    # JSON source canonical does not support Decimal; use the pinned core digest
    # for the full descriptive diagnostics (Decimal encoding).
    from human_review import sha256_obj as digest
    if set(provenance_seen)!=archive_keys():raise ValueError('archive scope mismatch')
    body=identity()|{'kind':'PREPARATION_REHEARSAL_RECEIPT','cells':declarations,
         'unique_native':len(native_seen),'diagnostics_sha256':digest({'liquidity':diagnostics,'dependence':dependence(cells)}),
         'status':'GAPS_REQUIRE_ADJUDICATION' if any(x['status']!='COMPLETE' for x in declarations) else 'SYNTHETIC_COMPLETE'}
    return body|{'receipt_sha256':digest(body)}

def admit(receipt,cells,expected_sha256):
    if receipt.get('receipt_sha256')!=expected_sha256 or receipt!=compose(cells):raise ValueError('receipt scope/digest')
    if receipt['status']!='SYNTHETIC_COMPLETE':raise ValueError('unadjudicated gaps; no implicit permission')
    return _admitted_rows(receipt,cells)

def _admitted_rows(receipt,cells):
    out={}
    for (a,b),x in cells.items():
        for tf,d in x['derived'].items():
            rows=[r|{'instrument':'SYNTHETIC_ONLY'} for r in d['analytical']]
            k=(a,tf,b);cov=next(v['timeframes'][tf] for v in receipt['cells'] if (v['asset'],v['block'])==(a,b))
            out[k]={'rows':rows,'sha256':fixture_digest(k,rows),'coverage':cov}
    if set(out)!=set(scope('DEV')):raise ValueError('scope')
    return out

def formal_entry(*a,**kw):raise RuntimeError('FORMAL_AUTHORITY_DISABLED')
