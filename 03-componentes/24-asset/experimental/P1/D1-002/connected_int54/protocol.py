"""Connected INT54 synthetic protocol core. No market network transport.
Only the CLI adapter may access the explicitly pinned Control/DEV endpoints.
"""
from __future__ import annotations
import calendar, hashlib, io, json, os, re, subprocess, tempfile, zipfile
from pathlib import Path
from datetime import datetime, timezone

PUB = "7e43661b7ad2b4286d286f4182c824ef1d101ef3d5b45f9ca3a18107c0c84edc"
PLAN_SHA = "f3aa6cc60aef887b949babbced7ac737b02bdaf8576b36b029edc9e8007a6c57"
PLAN_FILE_SHA = "8f52ddba178e5fffb217af6fb2015aed90e96fb0353b229ce86578da690ea82a"
ELIGIBILITY_SHA = "fd04e9067ad55e94a8b787b6c0443b4bd68ac71701b826252a2829dd0cfed4ad"
MODE = {"experiment":"ASSET-P1-D1-002","mode":"SYNTHETIC_ONLY","phase":"DEV","authorization":False,"audience":"DEV_INTEGRATION_SYNTHETIC_ONLY"}
CAP = 1024*1024
HEX = re.compile(r"^[0-9a-f]+$")
ASSETS = ("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT")

def require(ok, why):
    if not ok: raise ValueError(why)
def canon(x): return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")
def sha(x): return hashlib.sha256(x).hexdigest()
def hx(x,n): return isinstance(x,str) and len(x)==n and HEX.fullmatch(x) is not None

def plan(path):
    raw=Path(path).read_bytes()
    require(sha(raw)==PLAN_FILE_SHA,"plan file digest")
    p=json.loads(raw)
    require(p["plan_sha256"]==PLAN_SHA and p["eligibility_sha256"]==ELIGIBILITY_SHA and p["phase"]=="DEV" and p["mode"]=="SYNTHETIC_ONLY" and p["authorization"] is False,"plan identity")
    pairs=[tuple(x) for x in p["pairs"]]
    require(len(pairs)==len(set(pairs))==124 and pairs==sorted(pairs),"plan pairs")
    require(all(a in ASSETS and re.fullmatch(r"20(20|21|22|23)-(0[1-9]|1[0-2])",m) for a,m in pairs),"plan scope")
    return pairs

def make_scope(epoch,run,code,seed_git,pub=PUB):
    require(isinstance(epoch,str) and re.fullmatch(r"SYNTH-INT-[A-Z0-9-]{1,48}",epoch),"epoch")
    require(hx(run,32) and hx(code,64) and hx(seed_git,40) and hx(pub,64),"scope identifiers")
    core=MODE|{"epoch_id":epoch,"run_id":run,"plan_sha":PLAN_SHA,"eligibility_sha":ELIGIBILITY_SHA,"code_sha":code,"signing_pub":pub}
    seed=sha(canon(core|{"state":"GENESIS"}))
    body=core|{"seed_head":seed,"seed_git_sha":seed_git}
    return body|{"scope_sha":sha(canon(body))}

def check_scope(s):
    require(s==make_scope(s["epoch_id"],s["run_id"],s["code_sha"],s["seed_git_sha"],s["signing_pub"]),"scope mismatch")

def invoke(args, *, data=None):
    p=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15,env={k:v for k,v in os.environ.items() if k in {"PATH","HOME","LANG","LC_ALL"}})
    require(p.returncode==0,"cryptographic operation failed")
    return p.stdout

def signature(body,key_hex,pub):
    require(hx(key_hex,96) and key_hex.startswith("302e020100300506032b657004220420"),"PKCS8 key")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d); k=p/"key.der"; k.write_bytes(bytes.fromhex(key_hex));k.chmod(0o600)
        derived=invoke(["openssl","pkey","-inform","DER","-in",str(k),"-pubout","-outform","DER"])
        require(derived==bytes.fromhex("302a300506032b6570032100"+pub),"key mismatch")
        msg=p/"body";msg.write_bytes(canon(body))
        return invoke(["openssl","pkeyutl","-sign","-rawin","-keyform","DER","-inkey",str(k),"-in",str(msg)]).hex()

def sign(body,key_hex,pub):
    return {"body":body,"signature":signature(body,key_hex,pub)}

def verify(envelope,pub):
    require(isinstance(envelope,dict) and set(envelope)=={"body","signature"} and hx(envelope["signature"],128) and hx(pub,64),"signed envelope")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d); k=p/"public.der"; k.write_bytes(bytes.fromhex("302a300506032b6570032100"+pub))
        msg=p/"body";msg.write_bytes(canon(envelope["body"]));sig=p/"sig";sig.write_bytes(bytes.fromhex(envelope["signature"]))
        invoke(["openssl","pkeyutl","-verify","-rawin","-pubin","-keyform","DER","-inkey",str(k),"-in",str(msg),"-sigfile",str(sig)])
    return envelope["body"]

def grant_body(scope,now):
    check_scope(scope);require(type(now) is int and now>0,"clock")
    return scope|{"kind":"SYNTHETIC_GRANT_NOT_AUTHORIZATION","not_before":now-5,"expires":now+3000}
def check_grant(scope,env,now):
    check_scope(scope); b=verify(env,scope["signing_pub"])
    require(set(b)==set(scope)|{"kind","not_before","expires"} and all(b[k]==v for k,v in scope.items()) and b["kind"]=="SYNTHETIC_GRANT_NOT_AUTHORIZATION","grant scope")
    require(type(b["not_before"]) is int and type(b["expires"]) is int and b["not_before"]<=now<b["expires"] and 0<b["expires"]-b["not_before"]<=3600,"grant validity")
    return sha(canon(env))
def claim_head(s,grant_sha):
    require(hx(grant_sha,64),"grant hash")
    return sha("|".join(["SYNTH-INT-CLAIM",s["epoch_id"],s["run_id"],s["scope_sha"],s["seed_head"],s["seed_git_sha"],grant_sha]).encode("ascii"))

def fixture(a,m):
    require(a in ASSETS and re.fullmatch(r"20(20|21|22|23)-(0[1-9]|1[0-2])",m),"pair")
    y,mo=map(int,m.split("-"));t=calendar.timegm(datetime(y,mo,1,tzinfo=timezone.utc).utctimetuple())*1000
    base=f"{a}-1h-{m}"
    row=f"{t},100.0,102,99,101,1.20,{t+3599999},120,2,0,0,0\n".encode("ascii")
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
        z.writestr(zipfile.ZipInfo(base+".csv",date_time=(2000,1,1,0,0,0)),row)
    raw=buf.getvalue()
    return raw,f"{sha(raw)}  {base}.zip\n".encode("ascii")
def check_pair(a,m,raw,checksum):
    # Deterministic synthetic fixture: exact byte identity and parser checks.
    # Never accepts downloaded market data, even with a matching checksum.
    expect=fixture(a,m)
    require((raw,checksum)==expect,"fixture/checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        member=f"{a}-1h-{m}.csv"
        require(z.namelist()==[member] and len(z.read(member).decode("ascii").strip().split(","))==12,"fixture parser")
    return {"asset":a,"month":m,"zip_sha":sha(raw),"checksum_sha":sha(checksum),"zip_bytes":len(raw),"checksum_bytes":len(checksum)}
def file_names(a,m):
    b=f"{a}-1h-{m}.zip";return b,b+".CHECKSUM"
def manifest(s,g,c,rows):
    require(hx(g,64) and c==claim_head(s,g) and len(rows)==124,"manifest binding")
    return MODE|{"epoch_id":s["epoch_id"],"run_id":s["run_id"],"scope_sha":s["scope_sha"],"grant_sha":g,"claim_head":c,"archive_count":124,"archives":rows}
def materialize(s,g,c,pairs):
    files={};rows=[]
    for a,m in pairs:
        z,k=fixture(a,m);zn,kn=file_names(a,m);files[zn]=z;files[kn]=k;rows.append(check_pair(a,m,z,k))
    obj=manifest(s,g,c,rows)
    files["manifest.json"]=canon(obj)
    require(sum(map(len,files.values()))<=CAP and len(files)==249,"fixture cap")
    return files,obj
def verify_files(s,g,c,pairs,files):
    require(sum(map(len,files.values()))<=CAP,"fixture cap")
    names={n for a,m in pairs for n in file_names(a,m)}|{"manifest.json"}
    require(set(files)==names,"inventory mismatch")
    rows=[check_pair(a,m,*(files[n] for n in file_names(a,m))) for a,m in pairs]
    expected=manifest(s,g,c,rows)
    require(files["manifest.json"]==canon(expected),"manifest mismatch")
    return expected
def terminal_body(s,g,c,m):
    require(c==claim_head(s,g) and hx(m,64),"receipt binding")
    return MODE|{"kind":"SYNTHETIC_RECEIPT_NOT_AUTHORIZATION","epoch_id":s["epoch_id"],"run_id":s["run_id"],"scope_sha":s["scope_sha"],"seed_head":s["seed_head"],"seed_git_sha":s["seed_git_sha"],"signing_pub":s["signing_pub"],"grant_sha":g,"claim_head":c,"manifest_sha":m,"archive_count":124}
def check_terminal(s,g,c,m,envelope):
    require(verify(envelope,s["signing_pub"])==terminal_body(s,g,c,m),"terminal mismatch")
    return sha(canon(envelope))
