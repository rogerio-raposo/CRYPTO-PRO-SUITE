"""Offline DEV analytical admission and island replay candidate (CP91).
No real source loader, credentials, formal authorization, locks or network paths.
The real metadata verifier reads only already-provided immutable metadata bytes.
The only executable replay route below accepts explicit artificial fixtures.
"""
import gzip, hashlib, io, json, sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from phase_control_d1002 import canonical, scope, EXPERIMENT
from scored_metrics import TF_US, DAY, replay, single, validate_records
from selection_adapters import registry
from p1_profiles import canonical_profile_id

H=DAY//24
RUN='5b6da2721ab64fa39a79d9c6b7b0d100'
DECISION='33f0a3e5c8655e57232e32f3a18514706a1a8f668d771cf5b4723695d319c0c1'
MANIFEST='faae1e38fa02c05956da6aaa8b20b1c0bd90a95b8f8aa82e5546a8afcbb14050'
RECEIPT='bfd1caded4a1014eafb918da1d7bebb5301e4377dd82d5e8e3556a69395dd7c6'
PROVENANCE='1b13b1a5f5d4ddc96c0c55553cf2fe30a8b8eecf6f80759446dd2f457ac7f8a8'
ANCHOR='ed194aea0ded51f483b994c284b9367969b87b8d'
PUBLIC='47a9429d2777e360b99173e873bd9c1fe60b56ffcd5e70bf3623cabe8437b150'
SCOPE='bdb5eb483552ca22cefd27727c0cf093999608c694b5d2cc64e08bb7d77fd064'
MAX_GZIP=2*1024*1024; MAX_JSONL=16*1024*1024
class CandidateError(ValueError):pass

def require(ok,msg):
    if not ok:raise CandidateError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(raw,pin):
    require(type(raw) is bytes and 0<len(raw)<=2*1024*1024 and sha(raw)==pin,'metadata pin mismatch')
    try:d=json.loads(raw)
    except (ValueError,UnicodeError) as e:raise CandidateError('invalid metadata') from e
    require(type(d) is dict and canonical(d)==raw,'noncanonical metadata')
    return d

def key(c):return c['asset'],c['timeframe'],c['segment']
def gap_times(g):
    return [int(datetime.strptime(x['utc'],'%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc).timestamp())*1000000 for x in g['missing']]

def check_cells(cells,gaps):
    expected=scope('DEV');by={key(c):c for c in cells};gm={(g['asset'],g['segment']):g for g in gaps}
    require(len(cells)==len(by)==32 and set(by)==set(expected) and len(gaps)==len(gm)==16 and set(gm)=={(a,s) for a,_,s in expected},'DEV cell scope')
    for k,w in expected.items():
        c=by[k];g=gm[k[0],k[2]];t=gap_times(g);p=w.start_us-90*DAY;step=TF_US[k[1]]
        require(t==sorted(set(t)) and all(p<=x<w.end_us and x%H==0 for x in t),'gap time scope')
        require(all(z['region']==('score' if x>=w.start_us else 'prefix') for z,x in zip(g['missing'],t)),'gap region')
        require((c['start_us'],c['end_us'],c['prefix_start_us'])==(w.start_us,w.end_us,p),'window mismatch')
        require(c['missing_sha256']==sha(canonical(t)) and c['missing_native']==len(t) and c['missing_scored']==sum(x>=w.start_us for x in t),'gap identity')
        missing={x//step*step for x in t};lost=sum(x>=w.start_us for x in missing);n=(w.end_us-w.start_us)//step
        cov={'prefix_lost':len(missing)-lost,'score_expected':n,'score_kept':n-lost,'score_lost':lost}
        require(c['coverage']==g['coverage'][k[1]]==cov,'coverage identity')
        require(c['disposition']=='ADMISSIBLE_COMPLETE_BUCKETS_ONLY','disposition')
        for name in ('audit','analytical'):
            a=c[name];require(set(a)=={'canonical_sha256','path','rows','stored_bytes','stored_sha256'} and a['path']==f'{k[0]}-{k[2]}-{k[1]}-{name}.jsonl.gz','artifact scope')
            require(type(a['stored_bytes']) is int and 0<a['stored_bytes']<=MAX_GZIP and type(a['rows']) is int and a['rows']==(w.end_us-p)//step-(len(missing) if name=='analytical' else 0),'artifact count')
            require(all(type(a[x]) is str and len(a[x])==64 and all(z in '0123456789abcdef' for z in a[x]) for x in ('canonical_sha256','stored_sha256')),'artifact digest shape')
    return by,gm

def verify_real_metadata(decision,manifest,receipt,provenance,*,anchor):
    require(anchor==ANCHOR,'anchor mismatch')
    d,m,r,p=(decode(a,b) for a,b in ((decision,DECISION),(manifest,MANIFEST),(receipt,RECEIPT),(provenance,PROVENANCE)))
    pub=Ed25519PublicKey.from_public_bytes(bytes.fromhex(PUBLIC))
    for envelope in (r,p):
        try:pub.verify(bytes.fromhex(envelope['signature']),canonical(envelope['body']))
        except Exception as e:raise CandidateError('signature verification') from e
    require(d['owner_decision']=='APPROVED' and d['scope']=='DATA_ADMISSIBILITY_ONLY' and d['phase']==m['phase']=='DEV' and d['experiment']==m['experiment']==EXPERIMENT and d['run_id']==m['run_id']==r['body']['run_id']==RUN,'real metadata scope')
    require(d['formal_execution_authorized'] is m['authorization_for_formal_execution'] is r['body']['formal_execution_authorized'] is p['body']['formal_execution_authorized'] is False and d['execution_frozen'] is False,'no formal authorization')
    require(d['manifest_sha256']==r['body']['manifest_sha']==MANIFEST and d['receipt_sha256']==p['body']['receipt_sha']==RECEIPT and d['provenance_sha256']==PROVENANCE and d['terminal_anchor_commit']==anchor,'receipt binding')
    require(r['body']['scope_sha']==p['body']['scope_sha']==SCOPE and r['body']['gap_occurrences']==m['gap_occurrences']==68 and r['body']['status']=='INDEPENDENT_PREPARATION_VERIFIED_WITH_GAPS','receipt scope')
    require(d['source_plan_sha256']==m['plan_sha256'] and d['eligibility_sha256']==m['eligibility_sha256'] and d['source_pin_registry_sha256']==m['source_pin_registry_sha256'],'source identity')
    by,gm=check_cells(d['cells'],d['gap_lists']);require(len(m['cells'])==16 and len({(x['plan']['asset'],x['plan']['segment']) for x in m['cells']})==16,'manifest cells')
    for x in m['cells']:
        z=x['plan'];a,s=z['asset'],z['segment']
        for tf in TF_US:
            c=by[a,tf,s];v=x['derived'][tf]
            require(all(c[k]==z[k] for k in ('start_us','end_us','prefix_start_us')) and c['dataset_version']==x['dataset_version'] and c['audit']==v['audit'] and c['analytical']==v['analytical'] and c['missing_native']==x['missing_native'] and c['missing_scored']==x['missing_scored'] and c['missing_sha256']==v['missing_sha256'] and c['coverage']['score_kept']==v['scored_buckets'],'manifest cell mismatch')
    return {'status':'REAL_METADATA_VERIFIED_ONLY','cells':len(by),'gap_occurrences':sum(len(gap_times(g)) for g in gm.values()),'formal_execution_authorized':False}

def rows_from_blob(blob,ref):
    require(type(blob) is bytes and len(blob)==ref['stored_bytes']<=MAX_GZIP and sha(blob)==ref['stored_sha256'],'compressed artifact integrity')
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:raw=f.read(MAX_JSONL+1)
        require(len(raw)<=MAX_JSONL and sha(raw)==ref['canonical_sha256'],'canonical artifact integrity')
        lines=raw.splitlines(keepends=True);rows=[json.loads(x) for x in lines]
        require(len(rows)==ref['rows'] and all(type(r) is dict and canonical(r)==line for r,line in zip(rows,lines)),'noncanonical row/count')
    except (ValueError,OSError,EOFError,UnicodeError) as e:raise CandidateError('invalid bounded artifact') from e
    return rows

def _validate_cell(c,g,audit,analytical,*,instrument,venue):
    """Pure validation: full audit calendar and exact complete analytical subset."""
    w=scope('DEV')[key(c)];step=TF_US[w.timeframe];prefix=c['prefix_start_us'];gaps=set(gap_times(g));expected=[];last=None;island=0
    require(len(audit)==(w.end_us-prefix)//step,'audit coverage')
    for t,r in zip(range(prefix,w.end_us,step),audit):
        miss=sorted(gaps.intersection(range(t,t+step,H)))
        require(r['instrument']==instrument and r['venue']==venue and r['source_timeframe']=='1h' and r['data_origin']=='DERIVED' and r['market_type']=='spot' and r['dataset_version']==c['dataset_version'] and r['timeframe']==w.timeframe and r['open_time_us']==t and r['interval_end_us']==t+step and r['complete'] is (not miss) and r['missing_native_open_times_us']==miss and r['observed_native_bars']==step//H-len(miss) and 'analysis_island_id' not in r,'audit scope/completeness')
        require(type(r['data_quality_flags']) is list and ('MISSING_INTERVAL' in r['data_quality_flags'])==bool(miss),'gap flags')
        if miss:continue
        try:o,h,l,cl,v,q=(Decimal(r[k]) for k in ('open','high','low','close','volume','quote_volume'))
        except Exception as e:raise CandidateError('bad OHLCV') from e
        require(all(x.is_finite() for x in (o,h,l,cl,v,q)) and min(o,h,l,cl)>0 and h>=max(o,cl) and l<=min(o,cl) and v>=0 and q>=0 and type(r['trade_count']) is int and r['trade_count']>=0,'invalid complete OHLCV')
        if last is None or t!=last+step:island+=1
        expected.append(r|{'analysis_island_id':f"{c['dataset_version']}-{w.timeframe}-I{island:03d}"});last=t
    require(analytical==expected and sum(r['open_time_us']>=w.start_us for r in analytical)==c['coverage']['score_kept'],'analytical subset/island mismatch')
    return validate_records(analytical,w)

def validate_fixture_cell(c,g,audit,analytical):
    return _validate_cell(c,g,audit,analytical,instrument='SYNTHETIC_ONLY',venue='SYNTHETIC_ONLY')

def verify_real_cell_bytes(decision,manifest,receipt,provenance,*,anchor,cell_key,audit_blob,analytical_blob):
    """Future consumer contract: supplied bytes only, no loader or replay.
    No authority to obtain the actual candle bodies is implied by this function.
    """
    verify_real_metadata(decision,manifest,receipt,provenance,anchor=anchor)
    d=decode(decision,DECISION);by,gm=check_cells(d['cells'],d['gap_lists'])
    require(type(cell_key) is tuple and cell_key in by,'real cell outside DEV scope')
    c=by[cell_key];g=gm[cell_key[0],cell_key[2]]
    a=rows_from_blob(audit_blob,c['audit']);b=rows_from_blob(analytical_blob,c['analytical'])
    islands=_validate_cell(c,g,a,b,instrument=c['asset'],venue='Binance Spot')
    return {'status':'REAL_CELL_BYTES_VERIFIED_ONLY','cell':list(cell_key),'islands':len(islands),'scored_bars':c['coverage']['score_kept'],'formal_execution_authorized':False}

class FixtureLedger:
    """Local SQLite one-shot proof only; never a formal authority or distributed store."""
    def __init__(self,path):
        self.path=Path(path)
        with sqlite3.connect(self.path) as db:db.execute('CREATE TABLE IF NOT EXISTS claims (identity TEXT PRIMARY KEY, manifest TEXT NOT NULL, status TEXT NOT NULL, result TEXT)')
    def claim(self,identity,pin):
        try:
            with sqlite3.connect(self.path) as db:db.execute('INSERT INTO claims VALUES (?,?,?,NULL)',(identity,pin,'CLAIMED'))
        except sqlite3.IntegrityError as e:raise CandidateError('fixture replay denied') from e
    def finish(self,identity,result):
        with sqlite3.connect(self.path) as db:require(db.execute("UPDATE claims SET status='COMPLETE',result=? WHERE identity=? AND status='CLAIMED'",(result,identity)).rowcount==1,'fixture completion denied')

def replay_fixture(manifest,pin,identity,ledger,read_blob):
    """One-shot synthetic integration; every cell validated before any replay."""
    m=decode(manifest,pin);require(m['mode']=='SYNTHETIC_ONLY' and m['experiment']==EXPERIMENT and m['phase']=='DEV' and m['formal_execution_authorized'] is False and m['identity']==identity and type(identity) is str and identity.startswith('FIXTURE-'),'not a synthetic DEV identity')
    by,gm=check_cells(m['cells'],m['gap_lists']);require(all(c['dataset_version']==f'FIXTURE-{c["asset"]}-{c["segment"]}' for c in by.values()),'synthetic version')
    ledger.claim(identity,pin);loaded={}
    for k,c in sorted(by.items()):
        a,b=(rows_from_blob(read_blob(c[n]['path']),c[n]) for n in ('audit','analytical'))
        islands=validate_fixture_cell(c,gm[k[0],k[2]],a,b);loaded[k]=(b,len(islands))
    out=[]
    for k,(rows,islands) in sorted(loaded.items()):
        tf=k[1];w=scope('DEV')[k];d=next(iter(registry(tf,'M2').values()));p={'q':'0.25','b':'0','m':'2'}
        # One fixed artificial replay, not objective selection or a formal lock.
        pid=canonical_profile_id('M2',tf,d,p);r=replay(rows,w,profile_id=pid,detector=d,structural=p);s=single(rows,r,w)
        require(r['analysis_island_count']==islands and s['counts']['scored_bars']==by[k]['coverage']['score_kept'],'replay accounting')
        out.append({'cell':list(k),'islands':islands,'counts':s['counts'],'support':{n:v.support for n,v in s['metrics'].items()},'hard_blocker':s['hard_blocker'],'run_sha256':r['run_sha256']})
    result={'mode':'SYNTHETIC_ONLY','status':'FIXTURE_EVIDENCE_ONLY','formal_execution_authorized':False,'identity':identity,'manifest_sha256':pin,'cells':out,'candidate_lock':None}
    ledger.finish(identity,sha(canonical(result)));return result

def formal_entry(*args,**kwargs):
    raise CandidateError('FORMAL_DEV_DISABLED_PENDING_EXECUTION_FREEZE_AND_AUTHORIZATION')
