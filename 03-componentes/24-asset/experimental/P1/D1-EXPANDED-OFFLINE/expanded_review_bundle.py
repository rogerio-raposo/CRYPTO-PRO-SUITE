"""Synthetic R1 integration with frozen causal diagnostics and renderer; no formal review."""
import csv,io
from hashlib import sha256
from itertools import product
from human_review import blinded_alias_map,sha256_obj
from review_sampler import diagnostics
from review_package import prepare_panels,render_page,FIELDS,QUESTIONS,RESPONSES
from expanded_review import sample,answer_template
from expanded_scope import EXPERIMENT,ASSETS,BLOCKS,TF_US,verify_fixture_rows,profile_registry

def compose(inputs):
    """Every cell explicit: {source, runs}; hashes, aliases, windows from actual synthetic replays."""
    if set(inputs)!=set(product(ASSETS,TF_US,BLOCKS)):raise ValueError('incomplete review inputs')
    groups={};source=[]
    for a,tf in product(ASSETS,TF_US):
        profiles=set(inputs[a,tf,BLOCKS[0]]['runs'])
        reg=profile_registry()
        if any(pid not in reg or reg[pid][1]!=tf for pid in profiles):raise ValueError('profile outside frozen registry')
        aliases=blinded_alias_map(list(profiles));windows=[]
        for b in BLOCKS:
            k=(a,tf,b);item=inputs[k];src=item['source'];runs=item['runs']
            if set(runs)!=profiles:raise ValueError('profile scope differs across blocks')
            w=verify_fixture_rows(src['rows'],'DEV',k,expected_sha256=src['sha256'])
            if any(r.get('profile_id')!=pid for pid,r in runs.items()):raise ValueError('profile identity')
            if runs:windows.extend(diagnostics(src['rows'],w,runs,b,aliases))
            source.append({'asset':a,'tf':tf,'block':b,'input_sha256':src['sha256'],
                           'runs':{p:r['run_sha256'] for p,r in sorted(runs.items())}})
        groups[a,tf]=(tuple(windows),aliases)
    m=sample(groups);pages=[]
    for c in m['cases']:
        if c['status']!='SELECTED':continue
        a,tf,b=c['asset'],c['timeframe'],c['window']['segment'];item=inputs[a,tf,b]
        src,runs=item['source'],item['runs'];aliases=groups[a,tf][1]
        # Adapter to the frozen single-group panel preparation contract; new
        # outer manifest independently binds the expanded scope and all replays.
        sub={'asset':a,'timeframe':tf,'alias_map_sha256':sha256_obj(aliases),'cases':[c]}
        sub['manifest_sha256']=sha256_obj(sub)
        w=verify_fixture_rows(src['rows'],'DEV',(a,tf,b),expected_sha256=src['sha256'])
        pages.append(prepare_panels(sub,1,src['rows'],w,runs,aliases))
    body={'experiment':EXPERIMENT,'mode':'SYNTHETIC_ONLY','phase':'DEV','formal_execution_authorized':False,
          'manifest':m,'sources':source,'pages_sha256':sha256_obj(pages),'template_sha256':sha256(answer_template(m).encode()).hexdigest()}
    return body|{'bundle_sha256':sha256_obj(body)},pages

def verify(bundle,pages,expected_sha256):
    if (bundle.get('experiment')!=EXPERIMENT or bundle.get('mode')!='SYNTHETIC_ONLY' or bundle.get('phase')!='DEV' or bundle.get('formal_execution_authorized') is not False
        or bundle.get('bundle_sha256')!=expected_sha256 or sha256_obj({k:v for k,v in bundle.items() if k!='bundle_sha256'})!=expected_sha256
        or sha256_obj(pages)!=bundle['pages_sha256'] or sha256(answer_template(bundle['manifest']).encode()).hexdigest()!=bundle['template_sha256']):
        raise ValueError('review bundle digest/identity')
    expected=[r['caso'] for r in csv.DictReader(io.StringIO(answer_template(bundle['manifest'])),delimiter=';')]
    if [p['case'] for p in pages]!=expected:raise ValueError('review case order')
    return expected

def render(bundle,pages,expected_sha256):
    verify(bundle,pages,expected_sha256)
    if not pages:return None
    from matplotlib.backends.backend_pdf import PdfPages
    f=io.BytesIO()
    with PdfPages(f,metadata={'Title':'Asset PRO R1 synthetic only'}) as pdf:
        for p in pages:render_page(pdf,p,mode='SYNTHETIC_ONLY')
    return f.getvalue()

def parse_answers(text,bundle,pages,expected_sha256):
    expected=set(verify(bundle,pages,expected_sha256))
    reader=csv.DictReader(io.StringIO(text.lstrip('\ufeff')),delimiter=';',strict=True)
    if tuple(reader.fieldnames or ())!=FIELDS:raise ValueError('unexpected CSV columns')
    rows={}
    for row in reader:
        if None in row or any(v is None for v in row.values()) or row['caso'] not in expected or row['caso'] in rows or any(row[q] not in RESPONSES for q in QUESTIONS):
            raise ValueError('invalid answer')
        rows[row['caso']]=row
    if set(rows)!=expected:raise ValueError('incomplete answers')
    body={'experiment':EXPERIMENT,'mode':'SYNTHETIC_ONLY','formal_execution_authorized':False,
          'bundle_sha256':expected_sha256,'raw_sha256':sha256(text.encode()).hexdigest(),'answers':[rows[k] for k in sorted(rows)]}
    return body|{'sha256':sha256_obj(body)}
