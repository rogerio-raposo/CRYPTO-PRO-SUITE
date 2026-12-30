"""Authorized CP84 diagnostic: exactly one fixed DEV archive plus checksum; no writes."""
import csv, io, json, re, time, zipfile, sys
from pathlib import Path
OVERLAY=Path(__file__).resolve().parent/'cp82_quarantine'
sys.path.insert(0,str(OVERLAY))
import source_contract, real_dev_contract, real_dev_verifier
assert all(Path(m.__file__).resolve().parent==OVERLAY for m in (source_contract,real_dev_contract,real_dev_verifier))
from collections import Counter
from real_dev_contract import source_plan, verify_archive, ZIP_LIMIT, CHECKSUM_LIMIT, require, names
from real_dev_verifier import _parse
from real_dev_transport_v2 import bounded_get_candidate, TransportFault
from source_contract import sha, bounds, HOUR, ContractError, canonical

PAIR=source_plan()[4]
assert (PAIR["asset"],PAIR["month"])==("BTCUSDT","2021-02")
def inspect(raw,check):
    zname,_=names(PAIR)
    require(0<len(raw)<=ZIP_LIMIT and 0<len(check)<=CHECKSUM_LIMIT,"byte bounds")
    f=check.decode("utf-8").strip().split()
    require(len(f)==2 and re.fullmatch("[0-9a-fA-F]{64}",f[0]) and f[0].lower()==sha(raw) and f[1].lstrip("*")==zname,"checksum")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        require(len(members)==1 and members[0].filename==zname[:-4]+".csv" and not members[0].is_dir() and not members[0].flag_bits&1 and 0<members[0].file_size<=ZIP_LIMIT,"member")
        with z.open(members[0]) as stream: data=stream.read(ZIP_LIMIT+1)
        require(len(data)==members[0].file_size<=ZIP_LIMIT,"decompressed")
    start,end=bounds(PAIR["month"])
    counts=Counter(); deltas=Counter(); open_digits=Counter(); close_digits=Counter(); failures=[]; prior=None; n=0; observed_opens=set(); eligible=0; fatal=0
    for i,row in enumerate(csv.reader(io.StringIO(data.decode("utf-8"),newline=""),strict=True),1):
        require(i<=744 and len(row)==12 and all(re.fullmatch("[0-9]+",row[j]) for j in (0,6,8)),"row shape")
        n=i; a,b=int(row[0]),int(row[6]); t,c=a*1000,b*1000
        open_digits[len(row[0])]+=1; close_digits[len(row[6])]+=1; deltas[b-a]+=1
        flags=[]
        if not start<=t<end: flags.append("UTC_MONTH")
        if t%HOUR: flags.append("OPEN_ALIGNMENT")
        if c!=t+HOUR-1000:
            flags.append("CLOSE_OFFSET")
            if c<t: flags.append("CLOSE_BEFORE_OPEN")
            if not start<=c<end: flags.append("CLOSE_OUTSIDE_MONTH")
            if len(row[6])!=len(row[0]): flags.append("CLOSE_WIDTH_MISMATCH")
            if c>=t and c<t+HOUR-1000: flags.append("EARLY_CLOSE")
            if c>t+HOUR-1000: flags.append("LATE_CLOSE")
        if prior is not None and t<=prior: flags.append("ORDER")
        prior=t
        if start<=t<end and t%HOUR==0: observed_opens.add(t)
        timestamp_quarantinable=bool(flags) and set(flags)=={"CLOSE_OFFSET","CLOSE_BEFORE_OPEN"}
        eligible+=int(timestamp_quarantinable); fatal+=int(bool(flags) and not timestamp_quarantinable)
        for flag in flags: counts[flag]+=1
        if flags and len(failures)<24: failures.append({"row":i,"source_open":a,"source_close":b,"flags":flags,"timestamp_quarantinable":timestamp_quarantinable,"source_row_sha256":sha(canonical(row))})
    require(n>0,"empty")
    def outcome(fn):
        try: rows,prov=fn(PAIR,raw,check); return {"result":"PASS","rows":len(rows),"quarantined_rows":prov["quarantined_row_count"]}
        except ContractError as e:
            allowed={"timestamp month/unit/boundary mismatch","source ordering/unit/bounds","duplicate or nonchronological source row"}
            return {"result":"DENIED","reason":str(e) if str(e) in allowed else "OTHER_CONTRACT"}
    return {"asset":PAIR["asset"],"month":PAIR["month"],"zip_sha256":sha(raw),"checksum_sha256":sha(check),
            "zip_bytes":len(raw),"checksum_bytes":len(check),"rows":n,"expected_ms_close_delta":3599999,
            "open_digits":dict(open_digits),"close_digits":dict(close_digits),"close_delta_counts":dict(deltas.most_common(20)),
            "expected_hourly_slots":(end-start)//HOUR,"missing_aligned_open_slots":(end-start)//HOUR-len(observed_opens),"timestamp_quarantinable_rows":eligible,"timestamp_fatal_rows":fatal,"distinct_close_deltas":len(deltas),"failures_by_type":dict(counts),"sample_failures":failures,
            "producer":outcome(verify_archive),"independent_verifier":outcome(_parse)}
def main():
    deadline=time.monotonic()+110
    check=bounded_get_candidate(PAIR["url"]+".CHECKSUM",CHECKSUM_LIMIT,deadline=deadline)
    raw=bounded_get_candidate(PAIR["url"],ZIP_LIMIT,deadline=deadline)
    print("CP84_DIAGNOSTIC "+json.dumps(inspect(raw,check),sort_keys=True,separators=(",",":")),flush=True)
if __name__=="__main__":
    try:main()
    except TransportFault as exc:print("CP84_DENIED TRANSPORT_"+exc.code.name,flush=True);raise SystemExit(1) from None
    except Exception:print("CP84_DENIED VALIDATION_OR_RUNTIME",flush=True);raise SystemExit(1) from None
