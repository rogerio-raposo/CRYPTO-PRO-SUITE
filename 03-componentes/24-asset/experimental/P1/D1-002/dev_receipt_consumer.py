"""Independent DEV source receipt verifier, OFFLINE_REHEARSAL only.

Current authority head and public key must originate outside artifact storage.
No formal loader; no D1 metrics or market access.
"""
import json,stat,os,re
from pathlib import Path
from hashlib import sha256
from cryptography.exceptions import InvalidSignature
from phase_control_d1002 import EXPERIMENT,scope,canonical,GateError
from datafeed_consumer import expected_months
from scored_metrics import DAY

ELIGIBILITY="fd04e9067ad55e94a8b787b6c0443b4bd68ac71701b826252a2829dd0cfed4ad"
BASE="https://data.binance.vision/data/spot/monthly/klines"
def require(ok,msg):
    if not ok:raise GateError(msg)
def digest(raw):return sha256(raw).hexdigest()
def hexhash(x):return isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None
def expected_plan():
    pairs=sorted({(a,m["month"]) for (a,tf,s),w in scope("DEV").items() if tf=="4h" for m in expected_months(w.start_us-90*DAY,w.end_us)})
    require(len(pairs)==124,"scope count")
    return [{"asset":a,"month":m,"url":f"{BASE}/{a}/1h/{a}-1h-{m}.zip"} for a,m in pairs]
def private_dir(p):
    require(p.is_absolute() and p.resolve()==p and p.is_dir() and p.stat().st_uid==os.getuid() and stat.S_IMODE(p.stat().st_mode)==0o700,"private artifact scope")
def read_file(p,limit):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o600 and 0<st.st_size<=limit,"file scope/size")
        data=f.read(limit+1);require(len(data)==st.st_size and len(data)<=limit,"file read size")
        return data
def verify_source_receipt(directory,*,public_key,authority_head,code_sha256):
    """Only synthetic artifacts. Verify exact signed manifest and external
    terminal head before opening any archive/checksum bodies."""
    p=Path(directory)
    private_dir(p)
    require(re.fullmatch(r"[0-9a-f]{32}",p.name) is not None,"pending/invalid run directory")
    receipt_raw=read_file(p/"receipt.json",16384);receipt=json.loads(receipt_raw)
    require(hexhash(authority_head) and digest(canonical(receipt))==authority_head,"external terminal head mismatch")
    try:
        require(set(receipt)=={"body","signature"},"receipt envelope")
        body=receipt["body"];public_key.verify(bytes.fromhex(receipt["signature"]),canonical(body))
    except (InvalidSignature,KeyError,ValueError,TypeError) as e:raise GateError("receipt signature invalid") from e
    rows=expected_plan()
    identity={"experiment":EXPERIMENT,"mode":"OFFLINE_REHEARSAL","phase":"DEV","audience":"DEV_PREPARATION_ONLY",
              "plan_sha256":digest(canonical(rows)),"eligibility_sha256":ELIGIBILITY,"code_sha256":code_sha256}
    require(hexhash(code_sha256) and set(body)==set(identity)|{"run_id","previous_head","manifest_sha256","completed_at","status"} and
            all(body.get(k)==v for k,v in identity.items()) and body["run_id"]==p.name and body["status"]=="REHEARSAL_COMPLETE" and hexhash(body["previous_head"]) and hexhash(body["manifest_sha256"]) and type(body["completed_at"])==int,"receipt identity")
    raw=read_file(p/"manifest.json",1024*1024);require(digest(raw)==body["manifest_sha256"],"manifest bound to receipt")
    m=json.loads(raw)
    require(set(m)==set(identity)|{"run_id","grant_sha256","claim_head","archives","status"} and
            all(m.get(k)==v for k,v in identity.items()) and m["run_id"]==p.name and m["claim_head"]==body["previous_head"] and hexhash(m["grant_sha256"]) and m["status"]=="REHEARSAL_SOURCE_ONLY","manifest identity")
    require(len(m["archives"])==len(rows),"archive count")
    names={"receipt.json","manifest.json"}
    for exp,r in zip(rows,m["archives"]):
        fname=exp["url"].rsplit("/",1)[1]
        require(all(r.get(k)==v for k,v in exp.items()) and r.get("filename")==fname and r.get("source_timestamp_unit")=="ms" and type(r.get("row_count"))==int and r["row_count"]>0 and
                all(hexhash(r.get(k)) for k in ("archive_sha256","checksum_document_sha256")),"archive declaration")
        names.update((fname,fname+".CHECKSUM"))
    require({x.name for x in p.iterdir()}==names,"unexpected or missing files")
    for r in m["archives"]:
        check=read_file(p/(r["filename"]+".CHECKSUM"),4096);archive=read_file(p/r["filename"],20*1024*1024)
        require(len(check)==r["checksum_bytes"] and len(archive)==r["archive_bytes"] and digest(check)==r["checksum_document_sha256"] and digest(archive)==r["archive_sha256"],"archive/checksum integrity")
        fields=check.decode().strip().split()
        require(len(fields)==2 and fields[0].lower()==r["archive_sha256"] and fields[1].lstrip("*")==r["filename"],"published checksum binding")
    return {"status":"DEV_SOURCE_REHEARSAL_VERIFIED","archive_count":len(rows),"manifest_sha256":body["manifest_sha256"],"formal_access":"DISABLED"}
