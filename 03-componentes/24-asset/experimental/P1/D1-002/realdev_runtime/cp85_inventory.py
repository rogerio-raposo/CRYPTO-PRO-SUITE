"""Approved DEV-only forensic source inventory; no analytical output or persistence."""
import csv,io,json,re,sys,time,zipfile,hashlib
from pathlib import Path
from collections import Counter
OVERLAY=Path(__file__).resolve().parent/"cp82_quarantine"
sys.path.insert(0,str(OVERLAY))
import source_contract as sc, real_dev_contract as rc, real_dev_verifier as rv
from real_dev_transport_v2 import bounded_get_candidate,TransportFault,Failure
from diagnostic_codes_v2 import safe_code
assert all(Path(m.__file__).resolve().parent==OVERLAY for m in (sc,rc,rv))
PLAN=rc.source_plan()
assert len(PLAN)==124 and sc.sha(sc.canonical(PLAN))==rc.PLAN_SHA
DETAIL_LIMIT=24
DEADLINE_SECONDS=1800
def emit(kind,obj):
    print(kind+" "+sc.canonical(obj).decode().strip(),flush=True)
def timestamp(s):
    return int(s) if re.fullmatch(r"[0-9]{1,20}",s) else None
def outcome(fn,p,raw,check):
    try:
        rows,prov=fn(p,raw,check)
        return {"result":"PASS","accepted":len(rows),"quarantined":prov["quarantined_row_count"],"rows_sha":sc.sha(sc.canonical(rows)),"provenance_sha":sc.sha(sc.canonical(prov))}
    except sc.ContractError as e:
        return {"result":"DENIED","code":safe_code(e)}
    except (ValueError,UnicodeError,csv.Error,zipfile.BadZipFile):
        return {"result":"DENIED","code":"PARSER_INVALID_INPUT"}
def inspect(p,raw,check):
    rc.require(p in PLAN,"scope")
    d={"asset":p["asset"],"month":p["month"],"zip_sha256":sc.sha(raw),"checksum_sha256":sc.sha(check),"zip_bytes":len(raw),"checksum_bytes":len(check)}
    zname,_=rc.names(p);lo,hi=sc.bounds(p["month"]);scale=1000 if sc.timestamp_unit(p["month"])=="ms" else 1
    d.update(expected_slots=(hi-lo)//sc.HOUR,archive_flags=[],row_scan_complete=False)
    def reject(code):
        d["archive_flags"].append(code);d["classification"]="FATAL_ARCHIVE";return d
    if not 0<len(raw)<=rc.ZIP_LIMIT or not 0<len(check)<=rc.CHECKSUM_LIMIT:return reject("BODY_BOUND")
    try:
        f=check.decode("utf-8").strip().split()
    except UnicodeError:return reject("CHECKSUM_ENCODING")
    if not(len(f)==2 and re.fullmatch(r"[0-9a-fA-F]{64}",f[0]) and f[0].lower()==d["zip_sha256"] and f[1].lstrip("*")==zname):return reject("CHECKSUM_NAME_OR_HASH")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            m=z.infolist()
            if not(len(m)==1 and m[0].filename==zname[:-4]+".csv" and not m[0].is_dir() and not m[0].flag_bits&1 and 0<m[0].file_size<=rc.ZIP_LIMIT):return reject("ZIP_MEMBER")
            with z.open(m[0]) as stream:data=stream.read(rc.ZIP_LIMIT+1)
            if len(data)!=m[0].file_size or len(data)>rc.ZIP_LIMIT:return reject("ZIP_LENGTH")
    except (zipfile.BadZipFile,OSError,RuntimeError,NotImplementedError):return reject("ZIP_INVALID")
    counts=Counter(); details=[]; observed=set(); canonical_slots=set(); prior=None; valid=quarantinable=fatal=n=0
    try:
        for i,row in enumerate(csv.reader(io.StringIO(data.decode("utf-8"),newline=""),strict=True),1):
            n=i
            if i>744:return reject("ROW_BOUND")
            flags=[]; q=False
            if len(row)!=12:flags.append("COLUMNS")
            else:
                a,b=timestamp(row[0]),timestamp(row[6]);t=None if a is None else a*scale;c=None if b is None else b*scale
                if a is None or b is None or not re.fullmatch(r"[0-9]+",row[8]):flags.append("INTEGER")
                if t is not None:
                    if not lo<=t<hi:flags.append("OPEN_MONTH")
                    if t%sc.HOUR:flags.append("OPEN_ALIGNMENT")
                    if prior is not None and t<=prior:flags.append("ORDER")
                    if t in observed:flags.append("DUPLICATE_OPEN")
                    prior=t
                    if lo<=t<hi and t%sc.HOUR==0:observed.add(t)
                if t is not None and c is not None and c!=t+sc.HOUR-scale:
                    flags.append("CLOSE_OFFSET")
                    if c<t:flags.append("CLOSE_BEFORE_OPEN")
                    elif c<t+sc.HOUR-scale:flags.append("EARLY_CLOSE")
                    else:flags.append("LATE_CLOSE")
                    if not lo<=c<hi:flags.append("CLOSE_OUTSIDE_MONTH")
                    if len(row[6])!=len(row[0]):flags.append("CLOSE_WIDTH_MISMATCH")
                try:
                    o,h,l,cl,v,quote=(sc.dec(row[j]) for j in (1,2,3,4,5,7))
                    if not 0<l<=min(o,cl)<=max(o,cl)<=h:flags.append("OHLC")
                except sc.ContractError:flags.append("DECIMAL")
                q=set(flags)=={"CLOSE_OFFSET","CLOSE_BEFORE_OPEN"}
                if not flags:canonical_slots.add(t)
            if flags:
                counts.update(flags)
                if q:quarantinable+=1
                else:fatal+=1
                details.append({"row":i,"flags":flags,"classification":"CP82_QUARANTINABLE_ROW" if q else "FATAL_ROW","row_sha256":sc.sha(sc.canonical(row)),**({"source_open":a,"source_close":b} if len(row)==12 else {})})
            else:valid+=1
    except (csv.Error,UnicodeError):return reject("CSV_INVALID")
    if not n:return reject("EMPTY_ARCHIVE")
    missing=sorted(set(range(lo,hi,sc.HOUR))-observed)
    missing_valid=sorted(set(range(lo,hi,sc.HOUR))-canonical_slots)
    prod=outcome(rc.verify_archive,p,raw,check);ver=outcome(rv._parse,p,raw,check)
    agree=prod["result"]==ver["result"] and (prod["result"]=="DENIED" or prod==ver)
    expected_pass=fatal==0 and valid>0
    parity=agree and (prod["result"]=="PASS")==expected_pass and (not expected_pass or (prod["accepted"]==valid and prod["quarantined"]==quarantinable))
    classification=("VALIDATOR_DISAGREEMENT" if not parity else "FATAL_ROWS" if not expected_pass else "CP82_QUARANTINE" if quarantinable else "VALID")
    d.update(classification=classification,row_scan_complete=True,rows=n,valid_rows=valid,cp82_quarantinable_rows=quarantinable,fatal_rows=fatal,flags=dict(counts),anomaly_count=len(details),anomaly_sha=sc.sha(sc.canonical(details)),anomaly_samples=details[:DETAIL_LIMIT],anomaly_samples_truncated=len(details)>DETAIL_LIMIT,missing_open_slots=len(missing),missing_open_sha=sc.sha(sc.canonical(missing)),missing_open_samples=missing[:DETAIL_LIMIT],missing_usable_slots=len(missing_valid),missing_usable_sha=sc.sha(sc.canonical(missing_valid)),producer=prod,verifier=ver)
    return d

def inventory(get=bounded_get_candidate,clock=time.monotonic,output=emit):
    deadline=clock()+DEADLINE_SECONDS;total=requests=0;records=[];halt=None;digest=hashlib.sha256()
    for i,p in enumerate(PLAN,1):
        d={"asset":p["asset"],"month":p["month"]};stage="NONE"
        try:
            bodies=[]
            for suffix,lim in ((".CHECKSUM",rc.CHECKSUM_LIMIT),("",rc.ZIP_LIMIT)):
                stage="CHECKSUM" if suffix else "ZIP"
                cap=min(lim,rc.RAW_CAP-total)
                if cap<=0 or clock()>=deadline:raise sc.ContractError("BUDGET_OR_DEADLINE")
                requests+=1
                body=get(p["url"]+suffix,cap,deadline=deadline)
                if type(body) is not bytes or not 0<len(body)<=cap:raise sc.ContractError("TRANSPORT_BOUND")
                total+=len(body);bodies.append(body)
            d=inspect(p,bodies[1],bodies[0])
        except TransportFault as e:
            d.update(classification="TRANSPORT_INCOMPLETE",transport_code=e.code.name,request_stage=stage,row_scan_complete=False)
            if e.code!=Failure.HTTP_NOT_FOUND:halt="TRANSPORT_"+e.code.name
        except sc.ContractError:
            d.update(classification="SYSTEMIC_STOP",request_stage=stage,row_scan_complete=False);halt="SCOPE_BUDGET_RUNTIME"
        except Exception:
            d.update(classification="SYSTEMIC_STOP",request_stage=stage,row_scan_complete=False);halt="UNEXPECTED_RUNTIME"
        d["ordinal"]=i;records.append(d);digest.update(sc.canonical(d));output("CP85_PAIR",d)
        if halt:break
    classes=Counter(d["classification"] for d in records);flag_counts=Counter()
    for d in records:flag_counts.update(d.get("flags",{}))
    complete=len(records)==len(PLAN) and requests==248 and not halt and not classes["TRANSPORT_INCOMPLETE"] and not classes["SYSTEMIC_STOP"]
    summary={"coverage":"COMPLETE" if complete else "INCOMPLETE","pairs_expected":len(PLAN),"pairs_reported":len(records),"requests_attempted":requests,"raw_bytes_received":total,"classes":dict(classes),"row_scans_complete":sum(d.get("row_scan_complete",False) for d in records),"rows":sum(d.get("rows",0) for d in records),"valid_rows":sum(d.get("valid_rows",0) for d in records),"cp82_quarantinable_rows":sum(d.get("cp82_quarantinable_rows",0) for d in records),"fatal_rows":sum(d.get("fatal_rows",0) for d in records),"missing_open_slots":sum(d.get("missing_open_slots",0) for d in records),"missing_usable_slots":sum(d.get("missing_usable_slots",0) for d in records),"flags":dict(flag_counts),"records_sha256":digest.hexdigest(),"halt":halt}
    output("CP85_SUMMARY",summary);return summary
if __name__=="__main__":
    s=inventory();raise SystemExit(0 if s["coverage"]=="COMPLETE" else 1)
