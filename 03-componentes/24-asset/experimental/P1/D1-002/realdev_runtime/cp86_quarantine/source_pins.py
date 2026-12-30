"""CP85 owner-approved immutable source snapshot. No production override or network."""
import json,re
from pathlib import Path
from source_contract import plan,canonical,sha,ContractError
REGISTRY_PATH=Path(__file__).resolve().parent/"cp85_source_pins.json"
REGISTRY_SHA="7157b978ae82ff29353f372a3c07ebf04d11f61822e03aad131bdbffd5cc8bbe"
INVENTORY_SHA="ac46b876c473b1f93481fc78b06db0a1f24871e3a488337b2b325076cdf673e4"
PLAN_SHA="f3aa6cc60aef887b949babbced7ac737b02bdaf8576b36b029edc9e8007a6c57"
BASE="https://data.binance.vision/data/spot/monthly/klines"
def require(ok,message):
    if not ok:raise ContractError(message)
def hx(s):return type(s) is str and re.fullmatch("[0-9a-f]{64}",s) is not None
def frozen_plan():
    pairs=sorted({(r["asset"],m["month"]) for r in plan("DEV") for m in r["archives"]})
    result=[{"asset":a,"month":m,"url":f"{BASE}/{a}/1h/{a}-1h-{m}.zip"} for a,m in pairs]
    require(len(result)==124 and sha(canonical(result))==PLAN_SHA,"CP86 pinned plan")
    return result
def read_registry():
    try:raw=REGISTRY_PATH.read_bytes()
    except OSError as e:raise ContractError("CP86 source registry missing") from e
    require(0<len(raw)<=256*1024 and sha(raw)==REGISTRY_SHA,"CP86 source registry hash")
    try:d=json.loads(raw)
    except (ValueError,UnicodeError) as e:raise ContractError("CP86 source registry JSON") from e
    require(type(d) is dict and set(d)=={"kind","inventory_sha256","plan_sha256","entries"} and
        d["kind"]=="CP85_OWNER_APPROVED_DEV_SOURCE_PINS" and d["inventory_sha256"]==INVENTORY_SHA and d["plan_sha256"]==PLAN_SHA and canonical(d)==raw,"CP86 source registry identity")
    expected=frozen_plan()
    require(type(d["entries"]) is list and len(d["entries"])==len(expected),"CP86 source registry coverage")
    result={}
    for p,e in zip(expected,d["entries"]):
        require(type(e) is dict and set(e)=={"asset","month","zip_sha256","checksum_sha256","zip_bytes","checksum_bytes","rows","valid_rows","quarantined_rows"} and all(e[k]==p[k] for k in ("asset","month")),"CP86 source registry order/scope")
        require(hx(e["zip_sha256"]) and hx(e["checksum_sha256"]) and type(e["zip_bytes"]) is int and 0<e["zip_bytes"]<=20*1024*1024 and type(e["checksum_bytes"]) is int and 0<e["checksum_bytes"]<=4096,"CP86 source registry byte metadata")
        q=e["quarantined_rows"]
        require(type(q) is list and type(e["rows"]) is int and type(e["valid_rows"]) is int and 0<e["valid_rows"]<=e["rows"]<=744 and e["rows"]==e["valid_rows"]+len(q),"CP86 source registry count")
        for row in q:
            require(type(row) is dict and set(row)=={"source_row_number","open_time_us","source_close_time_us","reason","source_row_sha256"} and type(row["source_row_number"]) is int and 1<=row["source_row_number"]<=e["rows"] and all(type(row[k]) is int for k in ("open_time_us","source_close_time_us")) and row["reason"] in ("SOURCE_CLOSE_BEFORE_OPEN","SOURCE_EARLY_CLOSE") and hx(row["source_row_sha256"]),"CP86 source registry anomaly")
        require(len({r["source_row_number"] for r in q})==len(q),"CP86 source registry anomaly duplicate")
        result[(p["asset"],p["month"])]=e
    return result
def check_source(pair,raw,checksum):
    require(pair in frozen_plan(),"CP86 source pin scope")
    e=read_registry()[(pair["asset"],pair["month"])]
    require(type(raw) is bytes and len(raw)==e["zip_bytes"] and sha(raw)==e["zip_sha256"],"CP86 ZIP source drift")
    require(type(checksum) is bytes and len(checksum)==e["checksum_bytes"] and sha(checksum)==e["checksum_sha256"],"CP86 checksum source drift")
    return e
def check_provenance(e,prov):
    require(prov["raw_row_count"]==e["rows"] and prov["row_count"]==e["valid_rows"] and
        prov["quarantined_row_count"]==len(e["quarantined_rows"]) and prov["quarantined_rows"]==e["quarantined_rows"],"CP86 inventory provenance mismatch")
def manifest_identity():
    read_registry()
    return {"source_inventory_sha256":INVENTORY_SHA,"source_pin_registry_sha256":REGISTRY_SHA}
