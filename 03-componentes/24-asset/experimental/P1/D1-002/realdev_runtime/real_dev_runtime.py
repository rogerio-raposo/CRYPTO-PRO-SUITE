"""CP64 candidate direct adapters. No deployed live market entry point.
Adapters use fixed CP62 verified endpoints and role separation. Tests inject
command interfaces. Administrator seed and external CAS remain separate.
"""
import json, re, tempfile, time, subprocess, os
from pathlib import Path
from cryptography.hazmat.primitives.serialization import load_der_private_key, Encoding, PublicFormat
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from real_dev_acquirer import (check_scope,check_grant,check_budget,expected_claim,scope_hash,seed_hash,
    prefix,PUBLIC_PIN,hx,acquire_candidate)
from real_dev_contract import require,source_plan,names,RAW_CAP,DERIVED_CAP,ZIP_LIMIT,CHECKSUM_LIMIT
from real_dev_verifier import verify_preparation
from source_contract import canonical,sha,plan,ContractError

CONTROL="cps_realdev_control"
DEV="cps_realdev_dev"
BUCKET="dev-real"
LIMIT=DERIVED_CAP+2*1024**2
PINNED_DATAFEED="81316bcbfb71a37cd0cfd59bf610df914799af7b"

def literal(v):
    # SQL values from typed, canonical records only; no dynamic SQL identifiers.
    if type(v) is bool:return "TRUE" if v else "FALSE"
    if type(v) is int:return str(v)
    require(isinstance(v,str) and re.fullmatch(r"[A-Za-z0-9_./-]{1,160}",v) is not None,"SQL value")
    return "'"+v+"'"

def args(*values):return ",".join(literal(v) for v in values)
def query_rows(pg,role,table,cols,where):
    q=f"SELECT coalesce(json_agg(row_to_json(x)),'[]'::json)::text FROM (SELECT {cols} FROM {table} WHERE {where}) x;"
    r=json.loads(pg(role,q))
    require(type(r) is list and all(type(x) is dict for x in r),"SQL rows")
    return r

def scope_seed_doc(s):
    # Git SHA cannot be included in the blob whose enclosing commit it identifies.
    return {"kind":"REAL_DEV_GENESIS","scope":{k:v for k,v in s.items() if k!="seed_git_sha"}}

def verify_genesis(s,read_external):
    check_scope(s,s["code_sha"])
    observed=read_external(s["seed_git_sha"],"real-dev/genesis.json")
    require(observed==canonical(scope_seed_doc(s)),"external genesis mismatch")
    return True

def read_git_genesis(root,commit,path):
    require(hx(commit,40) and path=="real-dev/genesis.json","anchor path")
    env={k:v for k,v in os.environ.items() if k in {"PATH","HOME","LANG","LC_ALL"}}
    env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL="/dev/null",GIT_NO_REPLACE_OBJECTS="1")
    def run(*cmd):
        p=subprocess.run(["git","-C",str(root),*cmd],env=env,capture_output=True,timeout=10)
        require(p.returncode==0 and len(p.stdout)<=65536,"anchor object")
        return p.stdout
    require(run("rev-parse","--verify",commit+"^{commit}").strip()==commit.encode(),"anchor commit")
    return run("show",commit+":"+path)

def issue(pg,s,signer,read_external,*,now,expires,code_sha):
    check_scope(s,code_sha);verify_genesis(s,read_external)
    require(type(now) is int and type(expires) is int and 1800<expires-now<=3600,"grant window")
    body=s|{"not_before":now,"expires":expires}
    grant={"body":body,"signature":signer(canonical(body))}
    gsha=check_grant(s,grant,now)
    pg("authority",f"SELECT {CONTROL}.issue({args(s['epoch_id'],s['run_id'],s['scope_sha'],s['seed_head'],s['seed_git_sha'],gsha,now,expires)});")
    return grant

def vault_sign(data):
    k=load_der_private_key(bytes.fromhex(os.environ["REALDEV_SIGNING_PKCS8_HEX"]),password=None)
    require(isinstance(k,Ed25519PrivateKey) and
          k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()==PUBLIC_PIN,"signer pin")
    return k.sign(data).hex()

class Authority:
    def __init__(self,pg,read_external):self.pg,self.read_external=pg,read_external
    def assert_genesis(self,s):return verify_genesis(s,self.read_external)
    def claim(self,s,gsha):
        # No direct SELECT on epoch/state; fixed SECURITY DEFINER claim checks seed and grant.
        return self.pg("claim",f"SELECT {CONTROL}.claim({args(s['epoch_id'],s['run_id'],s['scope_sha'],s['seed_head'],s['seed_git_sha'],gsha)});")

def expected_names(s):
    raw={n for p in source_plan() for n in names(p)}
    prepared={"prepared-manifest.json"}
    for w in plan("DEV"):
        k=w["asset"]+"-"+w["segment"]
        prepared.add(k+"-native.jsonl.gz")
        prepared.update(k+"-"+tf+"-"+kind+".jsonl.gz" for tf in ("4h","1d") for kind in ("audit","analytical"))
    caps={prefix(s)+"raw/"+n:CHECKSUM_LIMIT if n.endswith(".CHECKSUM") else ZIP_LIMIT for n in raw}
    caps.update({prefix(s)+"prepared/"+n:2*1024**2 if n=="prepared-manifest.json" else DERIVED_CAP for n in prepared})
    require(len(caps)==329,"exact inventory names")
    return caps

def expected_scope(s):
    return {k:s[k] for k in ("run_id","scope_sha","mode","phase","is_authorization","formal_execution_authorized")}|{"prefix":prefix(s)}

def check_storage_scope(pg,role,s,p):
    where="run_id="+literal(s["run_id"])
    a=query_rows(pg,role,DEV+".run_scope","run_id,scope_sha,mode,phase,is_authorization,formal_execution_authorized,prefix",where)
    b=query_rows(pg,role,DEV+".pair_scope","asset,month",where)
    require(a==[expected_scope(s)] and sorted((x["asset"],x["month"]) for x in b)==
            sorted((x["asset"],x["month"]) for x in p),"SQL exact scope")
    return True

class Storage:
    def __init__(self,pg,aws,scope,mode):
        require(mode in ("RW","RO"),"mode")
        self.pg,self.aws,self.s,self.mode=pg,aws,scope,mode
        check_scope(scope,scope["code_sha"]);self.caps=expected_names(scope)
    def assert_scope(self,s,p):
        require(s==self.s and self.mode=="RW","storage scope")
        return check_storage_scope(self.pg,"dev_ingest",s,p)
    def inventory(self,p):
        require(p==prefix(self.s),"inventory prefix")
        d=json.loads(self.aws(self.mode,["s3api","list-objects-v2","--bucket",BUCKET,"--prefix",p,"--max-keys","1000","--no-paginate","--output","json"]))
        require(type(d) is dict and d.get("IsTruncated") is False,"inventory pagination")
        records=d.get("Contents",[])
        out={}
        for x in records:
            k,n=x["Key"],x["Size"]
            require(k in self.caps and k not in out and type(n) is int and 0<n<=self.caps[k],"inventory object")
            out[k]=n
        return out
    def put_once(self,key,data):
        require(self.mode=="RW" and key in self.caps and isinstance(data,bytes) and 0<len(data)<=self.caps[key],"put scope")
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"body";p.write_bytes(data);p.chmod(0o600)
            # No unconditional fallback: conditional PUT support must be proved in preflight.
            self.aws("RW",["s3api","put-object","--bucket",BUCKET,"--key",key,"--body",str(p),"--if-none-match","*"])
    def read_all(self):
        require(self.mode=="RO","verifier only")
        inv=self.inventory(prefix(self.s));require(set(inv)==set(self.caps),"incomplete inventory")
        root=prefix(self.s);raw={};prepared={}
        require(sum(v for k,v in inv.items() if k.startswith(root+"raw/"))<=RAW_CAP and
                sum(v for k,v in inv.items() if k.startswith(root+"prepared/"))<=LIMIT,"inventory total")
        for k,n in sorted(inv.items()):
            with tempfile.TemporaryDirectory() as folder:
                p=Path(folder)/"body"
                # Requested byte range bounds transfer; exact inventory and size checked again afterward.
                result=json.loads(self.aws("RO",["s3api","get-object","--bucket",BUCKET,"--key",k,"--range",f"bytes=0-{n-1}",str(p),"--output","json"]))
                require(result.get("ContentLength")==n and result.get("ContentRange")==f"bytes 0-{n-1}/{n}" and p.is_file() and not p.is_symlink() and p.stat().st_size==n,"GET length/range")
                data=p.read_bytes()
            dest=raw if k.startswith(root+"raw/") else prepared
            dest[k.rsplit("/",1)[1]]=data
        require(self.inventory(root)==inv,"inventory changed")
        return raw,prepared

def metadata(s,r):
    require(r["authorization_for_formal_execution"] is False,"formal gate")
    run=s["run_id"]
    archives=[dict(run_id=run,asset=x["asset"],month=x["month"],zip_sha=x["archive_sha256"],
        checksum_sha=x["checksum_document_sha256"],zip_bytes=x["archive_bytes"],checksum_bytes=x["checksum_bytes"],
        row_count=x["row_count"]) for x in r["archive_records"]]
    artifacts=[dict(run_id=run,object_name=x["path"],stored_sha=x["stored_sha256"],canonical_sha=x["canonical_sha256"],
        stored_bytes=x["stored_bytes"],row_count=x["rows"]) for x in r["artifact_records"]]
    require(len(archives)==124 and len(artifacts)==81,"metadata counts")
    manifest=dict(run_id=run,claim_head=r["claim_head"],manifest_sha=r["manifest_sha256"],archive_count=124,
        artifact_count=81,native_count=16,cell_count=32,raw_bytes=r["raw_bytes"],prepared_bytes=r["prepared_bytes"])
    return {"archive":archives,"artifact":artifacts,"manifest":[manifest]}

def persist(pg,s,r):
    tables=metadata(s,r);statements=["BEGIN;"]
    for table,records in tables.items():
        cols=",".join(records[0])
        rows=",".join("("+args(*row.values())+")" for row in records)
        statements.append(f"INSERT INTO {DEV}.{table} ({cols}) VALUES {rows};")
    statements.append("COMMIT;")
    pg("dev_ingest","\n".join(statements))

def verify_control(pg,s,g,now):
    gsha=check_grant(s,g,now);claim=expected_claim(s,gsha);w="epoch_id="+literal(s["epoch_id"])
    epoch=query_rows(pg,"control_verify",CONTROL+".epoch","*",w)
    state=query_rows(pg,"control_verify",CONTROL+".state","*",w)
    events=query_rows(pg,"control_verify",CONTROL+".event","seq,action,event_head",w)
    require(epoch==[s] and state==[dict(epoch_id=s["epoch_id"],status="CLAIMED",grant_sha=gsha,
        not_before=g["body"]["not_before"],expires=g["body"]["expires"],claim_head=claim,manifest_sha=None,receipt_sha=None)],"control state")
    require(sorted(events,key=lambda x:x["seq"])==[dict(seq=1,action="ISSUE",event_head=gsha),dict(seq=2,action="CLAIM",event_head=claim)],"control events")
    return claim,gsha

def reconcile(pg,storage,s,g,eligibility,read_external,*,now):
    verify_genesis(s,read_external)
    claim,gsha=verify_control(pg,s,g,now)
    check_storage_scope(pg,"dev_verify",s,source_plan())
    raw,prepared=storage.read_all()
    r=verify_preparation(raw,prepared,eligibility,run_id=s["run_id"])|{"claim_head":claim}
    for table,expected in metadata(s,r).items():
        actual=query_rows(pg,"dev_verify",DEV+"."+table,"*","run_id="+literal(s["run_id"]))
        require(sorted(map(canonical,actual))==sorted(map(canonical,expected)),"SQL metadata reconciliation "+table)
    require(verify_control(pg,s,g,now)==(claim,gsha),"control changed during verification")
    check_storage_scope(pg,"dev_verify",s,source_plan())
    return {"kind":"REAL_DEV_VERIFIED_PREPARATION","epoch_id":s["epoch_id"],"run_id":s["run_id"],
        "scope_sha":s["scope_sha"],"grant_sha":gsha,"claim_head":claim,"manifest_sha":r["manifest_sha256"],
        "raw_bytes":r["raw_bytes"],"prepared_bytes":r["prepared_bytes"],"gap_occurrences":r["gap_occurrences"],
        "status":r["status"],"formal_execution_authorized":False}

def live_entry(*args,**kwargs):
    raise ContractError("REAL_RUNTIME_DISABLED_PENDING_CONNECTED_PREFLIGHT")

# The administrator inserts scope/pair rows, never the runtime. The following
# generates transaction text only; it is intentionally not executed here.
def seed_sql(s):
    check_scope(s,s["code_sha"])
    e="BEGIN;\nINSERT INTO "+CONTROL+".epoch ("+",".join(sorted(s))+") VALUES ("+args(*(s[k] for k in sorted(s)))+");\nCOMMIT;"
    d=expected_scope(s)
    q="BEGIN;\nINSERT INTO "+DEV+".run_scope ("+",".join(d)+") VALUES ("+args(*d.values())+");\n"
    q+="INSERT INTO "+DEV+".pair_scope (run_id,asset,month) VALUES "+",".join("("+args(s["run_id"],p["asset"],p["month"])+")" for p in source_plan())+";\nCOMMIT;"
    return e,q

def create_receipt(s,grant,verified,signer,*,now):
    gsha=check_grant(s,grant,now)
    require(set(verified)=={"kind","epoch_id","run_id","scope_sha","grant_sha","claim_head","manifest_sha",
          "raw_bytes","prepared_bytes","gap_occurrences","status","formal_execution_authorized"},"receipt shape")
    require(verified["kind"]=="REAL_DEV_VERIFIED_PREPARATION" and
        all(verified[k]==s[k] for k in ("epoch_id","run_id","scope_sha")) and
        verified["grant_sha"]==gsha and verified["claim_head"]==expected_claim(s,gsha) and
        hx(verified["manifest_sha"],64) and verified["formal_execution_authorized"] is False and
        type(verified["raw_bytes"]) is int and 0<verified["raw_bytes"]<=RAW_CAP and
        type(verified["prepared_bytes"]) is int and 0<verified["prepared_bytes"]<=LIMIT and
        type(verified["gap_occurrences"]) is int and 0<=verified["gap_occurrences"]<=104544 and
        verified["status"]==("INDEPENDENT_PREPARATION_VERIFIED_WITH_GAPS" if verified["gap_occurrences"] else
        "INDEPENDENT_PREPARATION_VERIFIED"),"receipt values")
    return {"body":verified,"signature":signer(canonical(verified))}

def verify_receipt(s,grant,receipt,*,now):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    require(type(receipt) is dict and set(receipt)=={"body","signature"} and hx(receipt["signature"],128),"receipt envelope")
    create_receipt(s,grant,receipt["body"],lambda _:receipt["signature"],now=now)
    try:Ed25519PublicKey.from_public_bytes(bytes.fromhex(PUBLIC_PIN)).verify(bytes.fromhex(receipt["signature"]),canonical(receipt["body"]))
    except (ValueError,InvalidSignature) as exc:raise ContractError("receipt signature") from exc
    return sha(canonical(receipt))

def finish(pg,s,g,receipt,anchor_commit,assert_external_receipt,*,now):
    # External publisher must CAS exact signed receipt as terminal successor.
    # A real publisher and verifier-backed attestation are still unwired.
    rs=verify_receipt(s,g,receipt,now=now)
    require(hx(anchor_commit,40) and assert_external_receipt(s,anchor_commit,canonical(receipt)) is True,"receipt external anchor")
    b=receipt["body"]
    pg("authority",f"SELECT {CONTROL}.finish({args(s['epoch_id'],s['run_id'],s['scope_sha'],b['grant_sha'],b['claim_head'],b['manifest_sha'],rs)});")
    return rs
