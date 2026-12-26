"""CP36 synthetic global ledger verifier. No formal authorization or network.
An independent trust source supplies the public key AND expected terminal head.
"""
import hashlib,json,re,time
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

EXPERIMENT="ASSET-P1-D1-002"
GENESIS=hashlib.sha256(b"ASSET-P1-D1-002:NEON_HOM03:GLOBAL_GENESIS").hexdigest()
FIELDS={"experiment","mode","phase","seq","previous_head","run_id","action","expires_epoch","manifest_sha256"}
class LedgerError(ValueError):pass
def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n"
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def require(cond,msg):
    if not cond:raise LedgerError(msg)
def ishash(x):return isinstance(x,str) and re.fullmatch("[0-9a-f]{64}",x)!=None
def event(private,seq,head,run,action,expiry,manifest=None):
    body=dict(experiment=EXPERIMENT,mode="SYNTHETIC_ONLY",phase="DEV",seq=seq,previous_head=head,
              run_id=run,action=action,expires_epoch=expiry,manifest_sha256=manifest)
    return canonical({"body":body,"signature":private.sign(canonical(body).encode()).hex()})
def verify(envelopes,public_hex,expected_head):
    require(ishash(expected_head),"trusted head required")
    try:pub=Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_hex))
    except (ValueError,TypeError):raise LedgerError("bad public key") from None
    head=GENESIS;states={}
    for seq,raw in enumerate(envelopes,1):
        try:
            env=json.loads(raw)
            require(set(env)=={"body","signature"} and canonical(env)==raw,"canonical envelope")
            body=env["body"];require(set(body)==FIELDS,"event fields")
            pub.verify(bytes.fromhex(env["signature"]),canonical(body).encode())
        except (ValueError,TypeError,InvalidSignature,KeyError):
            raise LedgerError("signature or shape invalid") from None
        require(body["experiment"]==EXPERIMENT and body["phase"]=="DEV" and body["mode"]=="SYNTHETIC_ONLY","scope")
        require(type(body["seq"]) is int and body["seq"]==seq and body["previous_head"]==head,"sequence/previous head")
        run=body["run_id"];action=body["action"];expiry=body["expires_epoch"];manifest=body["manifest_sha256"]
        require(isinstance(run,str) and re.fullmatch(r"HOM3-[A-Z0-9-]+",run) and type(expiry) is int and expiry>0,"run identity")
        if action=="ISSUE":
            require(run not in states and manifest is None,"duplicate/invalid issue")
            states[run]=("READY",expiry)
        elif action=="CLAIM":
            require(states.get(run)==("READY",expiry) and manifest is None,"invalid claim")
            states[run]=("CLAIMED",expiry)
        elif action=="COMPLETE":
            require(states.get(run)==("CLAIMED",expiry) and ishash(manifest),"invalid completion")
            states[run]=("COMPLETE",expiry)
        else:raise LedgerError("unknown action")
        head=sha(raw)
    require(head==expected_head,"external terminal head mismatch (rollback/truncation)")
    return {"mode":"SYNTHETIC_ONLY","head":head,"events":len(envelopes),"states":{k:v[0] for k,v in states.items()}}
def fixture():
    key=Ed25519PrivateKey.generate()
    public=key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()
    expiry=int(time.time())+1800;head=GENESIS;out=[]
    for i,action in enumerate(("ISSUE","CLAIM","COMPLETE"),1):
        raw=event(key,i,head,"HOM3-ANCHOR-001",action,expiry,"f"*64 if action=="COMPLETE" else None)
        out.append(raw);head=sha(raw)
    return {"public_key":public,"genesis":GENESIS,"terminal_head":head,"envelopes":out,"expiry":expiry}
if __name__=="__main__":
    print(json.dumps(fixture(),sort_keys=True))
