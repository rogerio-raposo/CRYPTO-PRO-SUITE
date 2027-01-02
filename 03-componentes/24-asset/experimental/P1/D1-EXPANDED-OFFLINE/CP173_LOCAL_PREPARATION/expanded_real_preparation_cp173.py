"""CP173: expanded DEV preparation recipe for supplied bytes, not a hosted entry.
Uses pinned CP86 quarantine semantics prospectively; no gap adjudication implied.
No detector, selection, real authority, storage client or network call.
"""
import csv,io,zipfile,gzip,re,json
from expanded_source import (ASSETS,HOUR,DAY,archive_keys,plan,bounds,timestamp_unit,dec,text,sha,canonical,jsonl,
                             derive_window,validate_eligibility,ContractError)
from expanded_diagnostics import coverage_liquidity,dependence
from human_review import sha256_obj
FORMAL_CANDIDATE='ASSET-P1-D1-EXPANDED-001'
MODE='REAL_DEV_PREPARATION_ONLY'
BASE='https://data.binance.vision/data/spot/monthly/klines'
ZIP_LIMIT=20*1024*1024
CHECKSUM_LIMIT=4096
RAW_CAP=128*1024*1024
DERIVED_CAP=256*1024*1024
# Owner-approved CP172 exception: one exact row in one exact raw source.
LATE_CLOSE_PIN={
    "asset":"SOLUSDT","month":"2021-12","row_number":557,
    "archive_sha256":"e6e88ff1edc3a6910df90bbe311e0ec071913bd8673307adb4d4ecf41db4ef5e",
    "checksum_sha256":"e459d2540fbe3622ebf3e3a9b0cd36470d386816d2912298696f5ae14612b7e2",
    "row_sha256":"5ee281ebe7c6d0cb16a8f658a6bfbdcf3b17f4a47bf4ccd77963e7068b3cae1f",
    "open_time_us":1640318400000000,"source_close_time_us":1640322000475000,
    "reason":"SOURCE_LATE_CLOSE"
}

def require(ok,msg):
    if not ok:raise ContractError(msg)
def source_plan():
    out=[{'asset':a,'month':m,'url':f'{BASE}/{a}/1h/{a}-1h-{m}.zip'} for a,m in sorted(archive_keys())]
    require(len(out)==132,'expanded archive roster')
    return out
def names(r):
    n=r['url'].rsplit('/',1)[-1];return n,n+'.CHECKSUM'
def bounds_for_url(url):
    allow={r['url']:ZIP_LIMIT for r in source_plan()}
    allow.update({r['url']+'.CHECKSUM':CHECKSUM_LIMIT for r in source_plan()})
    require(url in allow,'expanded DEV origin/scope')
    return allow[url]
# Adapt only the CP86 parser scope. Close-before-open / early close are
# quarantined verbatim; other integrity errors fail. No record gets admitted
# to an analytical runner without separate signed gap/QA adjudication.
def parse_archive(asset,month,archive,checksum,*,allow_quarantine=False):
    """Pure bytes-to-records, caller controls acquisition; fixtures only in this
    increment. Exact ZIP member identity and published checksum text."""
    if (asset,month) not in archive_keys():raise ContractError("archive outside expanded DEV scope")
    if allow_quarantine is True and not any(x["asset"]==asset and any(y["month"]==month for y in x["archives"]) for x in plan("DEV")):raise ContractError("quarantine DEV scope")
    base=f"{asset}-1h-{month}";unit=timestamp_unit(month);scale=1000 if unit=="ms" else 1
    if not isinstance(checksum,bytes):raise ContractError("checksum document must be bytes")
    fields=checksum.decode("utf-8").strip().split()
    if len(fields)!=2 or fields[1].lstrip("*")!=base+".zip" or not re.fullmatch(r"[0-9a-fA-F]{64}",fields[0]) or fields[0].lower()!=sha(archive):raise ContractError("checksum/name mismatch")
    target=(asset,month)==(LATE_CLOSE_PIN["asset"],LATE_CLOSE_PIN["month"])
    # Candidate only authorizes the preserved CP172 archive and checksum bytes.
    if target and allow_quarantine is True:
        require(sha(archive)==LATE_CLOSE_PIN["archive_sha256"] and sha(checksum)==LATE_CLOSE_PIN["checksum_sha256"],"CP173 exact target archive/checksum pin")
    start,end=bounds(month);rows=[];quarantine=[];previous=None;observed=0
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            if z.namelist()!=[base+".csv"]:raise ContractError("unexpected ZIP member identity")
            with z.open(base+".csv") as stream:
                reader=csv.reader(io.TextIOWrapper(stream,encoding="utf-8",newline=""),strict=True)
                for row in reader:
                    observed+=1
                    if observed>744:raise ContractError("hourly month row bound")
                    if len(row)!=12:raise ContractError("invalid kline column count")
                    if any(not re.fullmatch(r"[0-9]+",row[j]) for j in (0,6,8)):raise ContractError("invalid integer timestamp/trades")
                    t=int(row[0])*scale;close=int(row[6])*scale
                    if not start<=t<end or t%HOUR:raise ContractError("timestamp month/unit/boundary mismatch")
                    if previous is not None and t<=previous:raise ContractError("duplicate or nonchronological source row")
                    previous=t
                    reason=None
                    if allow_quarantine is True and start<=close<end and len(row[0])==len(row[6]):
                        if close<t:reason="SOURCE_CLOSE_BEFORE_OPEN"
                        elif t<close<t+HOUR-scale:reason="SOURCE_EARLY_CLOSE"
                        elif (target and observed==LATE_CLOSE_PIN["row_number"] and scale==1000
                              and close>t+HOUR-scale and close<t+2*HOUR-scale
                              and t==LATE_CLOSE_PIN["open_time_us"] and close==LATE_CLOSE_PIN["source_close_time_us"]
                              and sha(canonical(row))==LATE_CLOSE_PIN["row_sha256"]):
                            reason=LATE_CLOSE_PIN["reason"]
                    anomalous=reason is not None
                    if close!=t+HOUR-scale and not anomalous:raise ContractError("timestamp month/unit/boundary mismatch")
                    o,h,l,c,v,q=map(dec,[row[i] for i in (1,2,3,4,5,7)])
                    if min(o,h,l,c)<=0 or h<max(o,c) or l>min(o,c) or l>h:raise ContractError("invalid OHLC")
                    if anomalous:
                        quarantine.append({"source_row_number":observed,"open_time_us":t,"source_close_time_us":close,
                            "reason":reason,"source_row_sha256":sha(canonical(row))})
                        continue
                    rows.append({"instrument":asset,"venue":"Binance Spot","market_type":"spot","timeframe":"1h",
                                 "open_time_us":t,"interval_end_us":t+HOUR,"source_close_time_us":close,"source_timestamp_unit":unit,
                                 "open":text(o),"high":text(h),"low":text(l),"close":text(c),"volume":text(v),"quote_volume":text(q),
                                 "trade_count":int(row[8]),"data_origin":"NATIVE","data_quality_flags":["ZERO_VOLUME"] if v==0 else []})
    except (zipfile.BadZipFile,csv.Error,UnicodeError) as e:raise ContractError("invalid ZIP/CSV") from e
    if not rows:raise ContractError("empty archive")
    provenance={"asset":asset,"month":month,"source_timestamp_unit":unit,"archive_sha256":sha(archive),"checksum_document_sha256":sha(checksum),"row_count":len(rows)}
    if allow_quarantine is True:
        if observed!=len(rows)+len(quarantine):raise ContractError("archive row conservation")
        late=[q for q in quarantine if q["reason"]==LATE_CLOSE_PIN["reason"]]
        if target:
            require(len(late)==1 and late[0]["source_row_number"]==LATE_CLOSE_PIN["row_number"] and late[0]["source_row_sha256"]==LATE_CLOSE_PIN["row_sha256"],"CP173 exactly one pinned quarantine")
        else:require(not late,"CP173 foreign late-close quarantine")
        provenance.update(raw_row_count=observed,quarantined_row_count=len(quarantine),quarantined_rows=quarantine)
    return rows,provenance


def verify_archive(r,raw,check):
    require(r in source_plan() and type(raw) is bytes and type(check) is bytes and 0<len(raw)<=ZIP_LIMIT and 0<len(check)<=CHECKSUM_LIMIT,'archive scope/cap')
    zname,_=names(r)
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members=z.infolist()
            require(len(members)==1 and members[0].filename==zname[:-4]+'.csv' and not members[0].is_dir() and 0<members[0].file_size<=ZIP_LIMIT and not members[0].flag_bits&1,'ZIP member/size/encryption')
    except (zipfile.BadZipFile,OSError) as e:raise ContractError('invalid ZIP') from e
    rows,p=parse_archive(r['asset'],r['month'],raw,check,allow_quarantine=True)
    require(0<len(rows)<=p['raw_row_count']<=744 and p['raw_row_count']==len(rows)+p['quarantined_row_count'],'archive row conservation')
    return rows,p|{'archive_bytes':len(raw),'checksum_bytes':len(check)}
def gzip_bytes(raw):
    b=io.BytesIO()
    with gzip.GzipFile(fileobj=b,mode='wb',filename='',mtime=0,compresslevel=6) as f:f.write(raw)
    return b.getvalue()
def prepare_supplied(source_files,metadata,*,run_id):
    """Pure preparation for exact supplied bodies. Caller must establish
    authorized independent provenance before supplying real bytes.
    Returned objects are PRIVATE; never publish them in the CPS or Data Feed.
    """
    require(isinstance(run_id,str) and re.fullmatch('[0-9a-f]{32}',run_id),'run id')
    validate_eligibility(*metadata)
    pl=source_plan();require(set(source_files)=={n for r in pl for n in names(r)},'exact 264 source files')
    require(all(type(b) is bytes for b in source_files.values()) and sum(map(len,source_files.values()))<=RAW_CAP,'raw total cap')
    rows_by={};provenance={}
    for r in pl:
        z,c=names(r);k=(r['asset'],r['month'])
        rows_by[k],provenance[k]=verify_archive(r,source_files[z],source_files[c])
    files={};declarations=[];cells={}
    def emit(name,raw,rows=None):
        require(name not in files,'duplicate artifact')
        blob=gzip_bytes(raw) if rows is not None else raw
        require(sum(map(len,files.values()))+len(blob)<=DERIVED_CAP,'prepared total cap')
        files[name]=blob
        return dict(path=name,rows=rows,canonical_sha256=sha(raw),stored_sha256=sha(blob),stored_bytes=len(blob))
    def write_rows(name,rows):return emit(name,jsonl(rows),len(rows))
    for p in plan('DEV'):
        a,b=p['asset'],p['segment'];version=f'{FORMAL_CANDIDATE}-DEV-{a}-{b}-{run_id}'
        native=[x|{'dataset_version':version} for m in p['archives'] for x in rows_by[a,m['month']] if p['prefix_start_us']<=x['open_time_us']<p['end_us']]
        name=f'{a}-{b}';n=write_rows(name+'-native.jsonl.gz',native);derived={};filespec={}
        for tf in ('1d','4h'):
            d=derive_window(a,p['prefix_start_us'],p['end_us'],native,tf,dataset_version=version);derived[tf]=d
            filespec[tf]={'audit':write_rows(name+'-'+tf+'-audit.jsonl.gz',d['audit']),
                          'analytical':write_rows(name+'-'+tf+'-analytical.jsonl.gz',d['analytical']),'status':d['status']}
        gaps=derived['1d']['missing_native_open_times_us']
        require(gaps==derived['4h']['missing_native_open_times_us'] and len(gaps)==(p['end_us']-p['prefix_start_us'])//HOUR-len(native),'gap conservation')
        m={'plan':p,'experiment':FORMAL_CANDIDATE,'mode':MODE,'dataset_version':version,'missing_native_open_times_us':gaps}
        cell={'manifest':m,'native':native,'derived':derived};cells[a,b]=cell
        qa=coverage_liquidity(cell)
        declarations.append(m|{'native':n,'derived':filespec,'timeframes':qa['timeframes']})
    # Private diagnostic object encodes Decimal as text; correlation floats finite.
    diagnostic={'liquidity':[coverage_liquidity(cells[a,b])|{'missing_archives':'NONE_IN_EXACT_SOURCE_INVENTORY'} for a,b in sorted(cells)],'dependence':dependence(cells)}
    raw=(json.dumps(diagnostic,sort_keys=True,separators=(',',':'),allow_nan=False,default=str)+'\n').encode()
    dref=emit('quality-diagnostics.json',raw)
    body=dict(experiment=FORMAL_CANDIDATE,mode=MODE,phase='DEV',run_id=run_id,formal_execution_authorized=False,
              plan_sha256=sha(canonical(pl)),eligibility_sha256=[sha(v) for v in metadata],
              archives=[provenance[k] for k in sorted(provenance)],cells=declarations,
              diagnostics=dref,archive_count=132,prepared_artifact_count=122,
              status='GAPS_REQUIRE_ADJUDICATION' if any(x['missing_native_open_times_us'] for x in declarations) else 'PREPARED_PENDING_INDEPENDENT_VERIFICATION')
    require(len(files)==121,'prepared artifact roster before manifest')
    raw_manifest=canonical(body);require(len(raw_manifest)<=2*1024*1024,'manifest cap')
    emit('manifest.json',raw_manifest);require(len(files)==122,'prepared artifact roster')
    return files,body

def verify_prepared(source_files,metadata,run_id,prepared,manifest_pin):
    """Independent recomputation, exact file set and byte identity; no real signed receipt."""
    require(type(prepared) is dict and 'manifest.json' in prepared and sha(prepared['manifest.json'])==manifest_pin,'manifest pin')
    expected,m=prepare_supplied(source_files,metadata,run_id=run_id)
    require(expected==prepared,'recomputed prepared bytes mismatch')
    return dict(status='SUPPLIED_BYTES_VERIFIED_ONLY',experiment=FORMAL_CANDIDATE,phase='DEV',formal_execution_authorized=False,
                manifest_sha256=manifest_pin,raw_count=len(source_files),prepared_count=len(prepared),
                raw_bytes=sum(map(len,source_files.values())),prepared_bytes=sum(map(len,prepared.values())))
def live_entry(*a,**k):raise RuntimeError('HOSTED_AUTHORITY_AND_STORAGE_BINDING_REQUIRED')
