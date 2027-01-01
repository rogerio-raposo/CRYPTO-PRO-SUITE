"""CP164 expanded DEV candidate. Artificial input only; no formal entry or authorization."""
from datetime import date
from itertools import product
import hashlib,json,re
from types import MappingProxyType
from scored_metrics import TF_US,DAY,Window,validate_records
from phase_control_d1002 import digest,profile_registry
EXPERIMENT="ASSET-P1-D1-EXPANDED-OFFLINE-CP165"
MODE="SYNTHETIC_ONLY"
ORIGINAL=("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT")
NEW=("BNBUSDT","ADAUSDT","DOTUSDT","UNIUSDT","THETAUSDT","LTCUSDT","LINKUSDT","BCHUSDT")
ASSETS=ORIGINAL+NEW
CALENDAR=MappingProxyType({"C1":("2021-07-01","2021-11-01"),"C2":("2021-11-01","2022-03-01")})
BLOCKS=tuple(CALENDAR)
CELLS=tuple(product(ASSETS,BLOCKS))
def utc_us(x):
    return (date.fromisoformat(x)-date(1970,1,1)).days*DAY
def scope(phase):
    if phase!="DEV":raise ValueError("only expanded offline DEV")
    return {(a,t,s):Window(utc_us(CALENDAR[s][0]),utc_us(CALENDAR[s][1]),t)
            for a,t,s in product(ASSETS,TF_US,BLOCKS)}
def plan(phase="DEV"):
    return [dict(asset=a,timeframe=t,segment=s,start_us=w.start_us,end_us=w.end_us,
                 earliest_prefix_us=w.start_us-90*DAY,expected_scored_bars=(w.end_us-w.start_us)//TF_US[t])
            for (a,t,s),w in sorted(scope(phase).items())]
def manifest(code_sha256,fixture_sha256):
    if not all(isinstance(h,str) and re.fullmatch("[a-f0-9]{64}",h) for h in (code_sha256,fixture_sha256)):
        raise ValueError("invalid digest")
    d=dict(experiment=EXPERIMENT,mode=MODE,phase="DEV",kind="OFFLINE_SCOPE_MANIFEST",
           formal_execution_authorized=False,code_sha256=code_sha256,fixture_sha256=fixture_sha256,cells=plan())
    return d|{"sha256":digest(d)}
def validate_manifest(doc,*,code_sha256,fixture_sha256):
    if doc!=manifest(code_sha256,fixture_sha256):raise ValueError("manifest scope or digest mismatch")
    return doc
def fixture_digest(key,rows):
    return digest(dict(experiment=EXPERIMENT,mode=MODE,phase="DEV",cell=list(key),rows=rows))
def verify_fixture_rows(rows,phase,key,*,expected_sha256):
    w=scope(phase).get(key)
    if w is None or not rows or any(x.get("instrument")!="SYNTHETIC_ONLY" for x in rows):
        raise ValueError("unrecognized or non-synthetic rows")
    if fixture_digest(key,rows)!=expected_sha256:raise ValueError("fixture digest mismatch")
    validate_records(rows,w)
    return w
def formal_entry(*a,**k):
    raise RuntimeError("formal execution unavailable in offline candidate")
