"""D1-002 phase contract and offline state-machine rehearsal.
Formal acquisition/analysis is intentionally hard-disabled. Hash-chain tests
verify integrity/sequence, not authorization authenticity or durable isolation.
"""
from datetime import datetime,timezone
from itertools import product
import hashlib,json,re
from copy import deepcopy
from robust_reference import ASSETS
from scored_metrics import TF_US,DAY,Window,validate_records
from selection_adapters import registry,GRID
from p1_profiles import canonical_profile_id

EXPERIMENT="ASSET-P1-D1-002"
PHASES=("DEV","VAL","HOLDOUT")
CALENDAR={
 "DEV":{"2021H1":("2021-01-01","2021-07-01"),"2022JUNNOV":("2022-06-01","2022-12-01"),"2023H1":("2023-01-01","2023-07-01"),"2023H2":("2023-07-01","2024-01-01")},
 "VAL":{"2025H1":("2025-01-01","2025-07-01"),"2025H2":("2025-07-01","2026-01-01")},
 "HOLDOUT":{"2026JANMAY":("2026-01-01","2026-06-01"),"2026JUNOCT":("2026-06-01","2026-11-01")}
}
class GateError(ValueError):pass

def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)+"\n").encode()

def digest(obj):return hashlib.sha256(canonical(obj)).hexdigest()
def valid_hash(value):return isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) is not None
def seal(body):
    if "sha256" in body:raise GateError("reserved digest")
    return body|{"sha256":digest(body)}
def verify(doc,kind,expected=None):
    if not isinstance(doc,dict) or doc.get("experiment")!=EXPERIMENT or doc.get("kind")!=kind or doc.get("mode")!="OFFLINE_REHEARSAL":raise GateError("document identity or mode")
    h=doc.get("sha256")
    if not valid_hash(h) or h!=digest({k:v for k,v in doc.items() if k!="sha256"}) or (expected is not None and h!=expected):raise GateError("document digest")
    return doc

def utc_us(x):
    d=datetime.fromisoformat(x).replace(tzinfo=timezone.utc)
    return (d-datetime(1970,1,1,tzinfo=timezone.utc)).days*DAY

def scope(phase):
    if phase not in PHASES:raise GateError("unknown phase")
    return {(asset,tf,s):Window(utc_us(a),utc_us(b),tf) for asset,tf,(s,(a,b)) in product(ASSETS,TF_US,CALENDAR[phase].items())}

def plan(phase):
    return [{"asset":a,"timeframe":tf,"segment":s,"start_us":w.start_us,"end_us":w.end_us,
             "earliest_prefix_us":w.start_us-90*DAY,"expected_scored_bars":(w.end_us-w.start_us)//TF_US[tf]} for (a,tf,s),w in sorted(scope(phase).items())]

def rehearsal_manifest(phase,code_sha256,fixture_sha256):
    if not valid_hash(code_sha256) or not valid_hash(fixture_sha256):raise GateError("identity hash")
    return seal({"experiment":EXPERIMENT,"mode":"OFFLINE_REHEARSAL","kind":"PHASE_MANIFEST","phase":phase,
                 "code_sha256":code_sha256,"fixture_sha256":fixture_sha256,"cells":plan(phase)})

def validate_manifest(doc,phase,*,code_sha256,fixture_sha256):
    verify(doc,"PHASE_MANIFEST")
    if doc["phase"]!=phase or doc["cells"]!=plan(phase) or doc["code_sha256"]!=code_sha256 or doc["fixture_sha256"]!=fixture_sha256:raise GateError("manifest scope/identity")
    return doc

def verify_fixture_rows(rows,phase,key,*,expected_sha256):
    """Rehearsal rows are synthetic-only, timestamp-shifted fixtures, never a
    source manifest for real prices. Verify input hash before computation."""
    w=scope(phase).get(key)
    if w is None or any(x.get("instrument")!="SYNTHETIC_ONLY" for x in rows):raise GateError("unrecognized or non-synthetic rows")
    if not valid_hash(expected_sha256) or digest(rows)!=expected_sha256:raise GateError("fixture data integrity")
    validate_records(rows,w)
    return w

def profile_registry():
    return {canonical_profile_id(m,tf,d,dict(zip(("q","b","m"),p))): (m,tf)
            for m,tf in product(("M1","M2","M3"),TF_US) for d in registry(tf,m).values() for p in GRID}

def candidate_records(records):
    if not isinstance(records,list) or not records:raise GateError("empty candidate set")
    reg=profile_registry();ids=set();counts={}
    for r in records:
        if set(r)!={"profile_id","reference_sha256","evidence_sha256"}:raise GateError("exact candidate identity")
        pid=r["profile_id"]
        if pid not in reg or pid in ids or not valid_hash(r["reference_sha256"]) or not valid_hash(r["evidence_sha256"]):raise GateError("invalid candidate")
        ids.add(pid);g=reg[pid];counts[g]=counts.get(g,0)+1
        if counts[g]>3:raise GateError("family/timeframe capacity")
    return sorted(records,key=lambda r:r["profile_id"])

def lock(phase,records,*,manifest_sha256,reference_sha256,review_sha256,prior=None):
    if phase not in ("DEV","VAL") or any(not valid_hash(v) for v in (manifest_sha256,reference_sha256,review_sha256)):raise GateError("invalid lock scope")
    records=candidate_records(records)
    if phase=="DEV":
        if prior is not None:raise GateError("DEV lock must be first")
    else:
        verify_lock(prior,"DEV")
        if reference_sha256!=prior["reference_sha256"] or not all(r in prior["records"] for r in records):raise GateError("VAL replacement or reference mutation")
    return seal({"experiment":EXPERIMENT,"mode":"OFFLINE_REHEARSAL","kind":"CANDIDATE_LOCK","phase":phase,"records":records,
                 "manifest_sha256":manifest_sha256,"reference_sha256":reference_sha256,"review_sha256":review_sha256,
                 "prior_sha256":None if prior is None else prior["sha256"]})

def verify_lock(doc,phase):
    verify(doc,"CANDIDATE_LOCK")
    if doc["phase"]!=phase or doc["records"]!=candidate_records(doc["records"]) or any(not valid_hash(doc[k]) for k in ("manifest_sha256","reference_sha256","review_sha256")):raise GateError("invalid lock")
    if (phase=="DEV" and doc["prior_sha256"] is not None) or (phase=="VAL" and not valid_hash(doc["prior_sha256"])):raise GateError("bad lock chain")
    return doc

def rehearsal_receipt(phase,manifest,prior_lock=None):
    verify(manifest,"PHASE_MANIFEST")
    if manifest["phase"]!=phase:raise GateError("receipt scope")
    return seal({"experiment":EXPERIMENT,"mode":"OFFLINE_REHEARSAL","kind":"PHASE_RECEIPT","phase":phase,
                 "manifest_sha256":manifest["sha256"],"prior_lock_sha256":None if prior_lock is None else prior_lock["sha256"]})

class Rehearsal:
    """In-memory one-shot sequence; externally supplied test receipt digests.
    No formal authorization claim, no file or network access."""
    def __init__(self,*,code_sha256,fixture_sha256,trusted_receipts):
        self.code=code_sha256;self.fixture=fixture_sha256;self.trusted=dict(trusted_receipts)
        self.started={};self.completed={};self.locks={}
    def begin(self,phase,manifest,receipt,*,dev_lock=None,val_lock=None):
        validate_manifest(manifest,phase,code_sha256=self.code,fixture_sha256=self.fixture)
        if phase in self.started:raise GateError("repeat or concurrent phase")
        idx=PHASES.index(phase)
        if idx and PHASES[idx-1] not in self.completed:raise GateError("prior phase incomplete")
        prior=None
        if idx:
            verify_lock(dev_lock,"DEV")
            if dev_lock!=self.locks.get("DEV"):raise GateError("unrecognized DEV lock")
            prior=dev_lock
        if idx==2:
            verify_lock(val_lock,"VAL")
            if val_lock!=self.locks.get("VAL") or val_lock["prior_sha256"]!=dev_lock["sha256"] or val_lock["reference_sha256"]!=dev_lock["reference_sha256"] or not all(r in dev_lock["records"] for r in val_lock["records"]):raise GateError("unrecognized VAL lock")
            prior=val_lock
        if idx==0 and (dev_lock is not None or val_lock is not None) or idx==1 and val_lock is not None:raise GateError("future lock contamination")
        trusted=self.trusted.get(phase)
        if not valid_hash(trusted):raise GateError("no trusted rehearsal receipt")
        verify(receipt,"PHASE_RECEIPT",trusted)
        if receipt["phase"]!=phase or receipt["manifest_sha256"]!=manifest["sha256"] or receipt["prior_lock_sha256"]!=(None if prior is None else prior["sha256"]):raise GateError("receipt scope")
        self.started[phase]=manifest["sha256"]
        return {"status":"REHEARSAL_ONLY","candidates":None if prior is None else tuple(r["profile_id"] for r in prior["records"])}
    def finish(self,phase,*,result_sha256,phase_lock=None):
        if phase not in self.started or phase in self.completed or not valid_hash(result_sha256):raise GateError("invalid completion")
        if phase in ("DEV","VAL"):
            verify_lock(phase_lock,phase)
            if phase_lock["manifest_sha256"]!=self.started[phase]:raise GateError("lock manifest mismatch")
            if phase=="VAL":
                d=self.locks["DEV"]
                if phase_lock["prior_sha256"]!=d["sha256"] or phase_lock["reference_sha256"]!=d["reference_sha256"] or not all(r in d["records"] for r in phase_lock["records"]):raise GateError("VAL lock mutation")
            self.locks[phase]=deepcopy(phase_lock)
        elif phase_lock is not None:raise GateError("no replacement lock after HOLDOUT")
        self.completed[phase]=result_sha256

def formal_access(*args,**kwargs):
    """Hard stop before any loader callback. Future authenticated persistent
    controls, Execution Freeze, dataset integrity and approvals are separate."""
    raise GateError("FORMAL_ACCESS_DISABLED_EXECUTION_NOT_FROZEN")
