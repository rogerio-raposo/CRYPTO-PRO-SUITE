"""Independent governance signature channel (candidate; no live key provisioned).
A Git branch is only a delivery mailbox. Runtime SQL/S3/signing/Git credentials
cannot mint control-plane approval. No key is accepted from dispatch or env.
"""
import base64,json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from source_contract import canonical,sha,ContractError
from real_dev_contract import require
import activation_contract as ac
import real_dev_acquirer as a
import production_ports as ports
from production_stages import RunContext

# Intentionally absent. Future explicitly authorized setup pins a separately
# held governance public key; never reuse the existing grant/receipt key.
CONTROL_PLANE_PUBLIC_KEY=None
MAILBOX="experiment/asset-p1-d1-002-activation-mailbox"
MAX_ENVELOPE=16384

def decode(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_ENVELOPE,"capsule length")
    d=json.loads(raw)
    require(type(d) is dict and canonical(d)==raw,"canonical capsule")
    return d

def verify_signature(raw,public_key):
    require(a.hx(public_key,64) and public_key!=a.PUBLIC_PIN,"independent governance key unavailable")
    d=decode(raw)
    require(set(d)=={"body","signature"} and type(d["body"]) is dict and a.hx(d["signature"],128),"capsule envelope")
    try:Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key)).verify(bytes.fromhex(d["signature"]),canonical(d["body"]))
    except (InvalidSignature,ValueError) as exc:raise ContractError("governance signature") from exc
    return d["body"]

def pin(d):
    require(type(d) is dict and set(d)=={"commit","digest"},"pin fields")
    return ac.Pin(d["commit"],d["digest"])

def pre_genesis(raw,reader,ctx,clock,*,public_key):
    b=verify_signature(raw,public_key)
    require(set(b)=={"kind","scope","runner_sha","code_sha","approval_pin"} and b["kind"]=="PRE_GENESIS_APPROVAL" and
            b["runner_sha"]==ctx.runner_sha and b["code_sha"]==ctx.code_sha,"pre-genesis binding")
    s=b["scope"];a.check_scope(s,ctx.code_sha)
    require(s["seed_git_sha"]=="0"*40,"pre-genesis only")
    ac.approval(reader,pin(b["approval_pin"]),s,ctx,clock())
    return s

def activate(raw,reader,ctx,clock,*,public_key):
    b=verify_signature(raw,public_key)
    require(set(b)=={"kind","scope","runner_sha","code_sha","github_run_id","github_run_attempt","approval_pin","activation_pin","budget_pin"} and
      b["kind"]=="REAL_DEV_RUN_CAPSULE" and b["runner_sha"]==ctx.runner_sha and b["code_sha"]==ctx.code_sha and
      type(b["github_run_id"]) is int and b["github_run_id"]==ctx.github_run_id and type(b["github_run_attempt"]) is int and b["github_run_attempt"]==1,
      "capsule run identity")
    scope=b["scope"];a.check_scope(scope,ctx.code_sha)
    gate=ac.gate_reader(reader,pin(b["approval_pin"]),pin(b["activation_pin"]),clock)
    gate("issue",scope,ctx)
    budget=ac.budget_reader(reader,pin(b["budget_pin"]),gate,clock)
    return scope,gate,budget

def read_mailbox(request,ctx):
    """Untrusted delivery; no credentials/market in the capsule. Fixed GET only."""
    path="real-dev/activation/mailbox/"+str(ctx.github_run_id)+".json"
    r=request("GET",ports.ROOT+"/contents/"+path+"?ref="+MAILBOX,None)
    require(r.get("type")=="file" and r.get("path")==path and r.get("encoding")=="base64" and
      type(r.get("size")) is int and 0<r["size"]<=MAX_ENVELOPE,"mailbox response")
    raw=base64.b64decode("".join(r["content"].splitlines()),validate=True)
    require(len(raw)==r["size"],"mailbox length")
    return raw
