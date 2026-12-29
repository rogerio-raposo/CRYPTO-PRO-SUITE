"""Offline-only lifecycle assembly. No CLI, credential loading, or live adapter.
Git API is injected by a future workflow. No seed/issue/market call is enabled.
"""
import base64
from source_contract import canonical,sha
from real_dev_contract import require
from real_dev_acquirer import check_scope,check_grant,hx,scope_hash,seed_hash
from real_dev_runtime import scope_seed_doc,verify_genesis,seed_sql,create_receipt,verify_receipt,finish
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from real_dev_acquirer import PUBLIC_PIN

REPO="rogerio-raposo/CRYPTO-PRO-SUITE"
BRANCH="experiment/asset-p1-d1-002-realdev-anchor"
RUNNER_BRANCH="experiment/asset-p1-d1-002-real-dev-runner"
BASE="2f2ab64c86a7e53afd746619eaab44f5b41d3ffd"
GENESIS="real-dev/genesis.json"
ROUTE="repos/"+REPO
WORKFLOW=".github/workflows/asset-realdev-runtime-candidate.yml"

def read_blob(api,commit,path):
    require(hx(commit,40) and path.startswith("real-dev/") and ".." not in path.split("/"),"anchor route")
    r=api("GET",ROUTE+"/contents/"+path+"?ref="+commit,None)
    require(r["encoding"]=="base64" and type(r["content"]) is str and len(r["content"])<100000,"blob response")
    raw=base64.b64decode("".join(r["content"].split()),validate=True)
    require(len(raw)<=65536,"anchor object size")
    return raw

def head(api):
    h=api("GET",ROUTE+"/git/ref/heads/"+BRANCH,None)["object"]["sha"]
    require(hx(h,40),"anchor head")
    return h

def exact_successor(api,parent,commit,files,*,current=True):
    require(hx(parent,40) and hx(commit,40) and parent!=commit,"successor identity")
    if current:require(head(api)==commit,"anchor not current")
    r=api("GET",ROUTE+"/git/commits/"+commit,None)
    require(r["sha"]==commit and [x["sha"] for x in r["parents"]]==[parent],"anchor parent")
    diff=api("GET",ROUTE+"/compare/"+parent+"..."+commit,None)
    require(diff["ahead_by"]==1 and diff["behind_by"]==0 and diff["total_commits"]==1,"anchor diff ancestry")
    changes=diff["files"]
    require(len(changes)==len(files) and {x["filename"] for x in changes}==set(files) and
            all(x["status"]=="added" for x in changes),"anchor exact additions")
    for path,raw in files.items():require(read_blob(api,commit,path)==raw,"anchor readback")
    return True

def append(api,parent,files,message):
    """Exact single-parent append only; caller must be dedicated publisher."""
    require(head(api)==parent and 1<=len(files)<=2,"anchor parent moved")
    require(all(p==GENESIS or p.startswith("real-dev/terminal/") for p in files),"publication path")
    base=api("GET",ROUTE+"/git/commits/"+parent,None)
    require(base["sha"]==parent and hx(base["tree"]["sha"],40),"base tree")
    entries=[]
    for path,raw in sorted(files.items()):
        require(type(raw) is bytes and 0<len(raw)<=65536,"publication body")
        blob=api("POST",ROUTE+"/git/blobs",{"content":base64.b64encode(raw).decode(),"encoding":"base64"})["sha"]
        require(hx(blob,40),"blob identity")
        entries.append({"path":path,"mode":"100644","type":"blob","sha":blob})
    tree=api("POST",ROUTE+"/git/trees",{"base_tree":base["tree"]["sha"],"tree":entries})["sha"]
    require(hx(tree,40),"tree identity")
    commit=api("POST",ROUTE+"/git/commits",{"message":message,"tree":tree,"parents":[parent]})["sha"]
    exact_successor(api,parent,commit,files,current=False)
    require(head(api)==parent,"anchor moved before CAS")
    result=api("PATCH",ROUTE+"/git/refs/heads/"+BRANCH,{"sha":commit,"force":False})
    require(result["object"]["sha"]==commit,"CAS response")
    exact_successor(api,parent,commit,files)
    return commit

def seed_candidate(api,scope,code_sha):
    """Build/read back genesis and SQL text only. Never execute admin seed."""
    check_scope(scope,code_sha)
    # Avoid circular commit identifier: excluded from genesis document.
    require(scope["seed_git_sha"]=="0"*40,"unpublished seed placeholder")
    raw=canonical(scope_seed_doc(scope))
    commit=append(api,BASE,{GENESIS:raw},"Real DEV genesis candidate")
    bound=scope|{"seed_git_sha":commit}
    check_scope(bound,code_sha)
    verify_genesis(bound,lambda c,p:read_blob(api,c,p))
    return bound,seed_sql(bound)

def validate_run(run,jobs,*,runner_sha,run_id):
    # Inputs MUST come directly from the GitHub run and jobs APIs and the
    # trusted workflow needs context. These fields are not proof by themselves.
    require(type(run_id) is int and run_id>0 and hx(runner_sha,40),"run identity")
    require(run["id"]==run_id and run["run_attempt"]==1 and run["event"]=="workflow_dispatch" and
            run["head_sha"]==runner_sha and run["head_branch"]==RUNNER_BRANCH and
            run["path"].split("@")[0]==WORKFLOW and run["repository"]["full_name"]==REPO,"run provenance")
    require(type(jobs) is list and len(jobs)<=20,"job inventory")
    selected={}
    for name in ("executor","verifier"):
        rows=[j for j in jobs if j["name"]==name]
        require(len(rows)==1,"unique trusted job")
        j=rows[0]
        require(type(j["id"]) is int and j["id"]>0 and j["run_id"]==run_id and
                j["run_attempt"]==1 and j["head_sha"]==runner_sha and j["status"]=="completed" and
                j["conclusion"]=="success","trusted job outcome")
        selected[name]=j["id"]
    require(selected["executor"]!=selected["verifier"],"distinct jobs")
    return {"run_id":run_id,"attempt":1,"runner_sha":runner_sha,"executor_job":selected["executor"],"verifier_job":selected["verifier"]}

def terminal_candidate(scope,grant,verified,run,jobs,needs_digest,signer,*,runner_sha,run_id,now):
    provenance=validate_run(run,jobs,runner_sha=runner_sha,run_id=run_id)
    # needs_digest comes only from pinned verifier's trusted output, not a
    # dispatch input, executor-supplied assertion or manually entered value.
    require(hx(needs_digest,64) and needs_digest==sha(canonical(verified)),"verifier output mismatch")
    receipt=create_receipt(scope,grant,verified,signer,now=now)
    rs=verify_receipt(scope,grant,receipt,now=now)
    body={"kind":"REAL_DEV_TERMINAL_PROVENANCE","run":provenance,"scope_sha":scope["scope_sha"],
          "seed_git_sha":scope["seed_git_sha"],"receipt_sha":rs,"verifier_output_sha":needs_digest,
          "formal_execution_authorized":False}
    return receipt,{"body":body,"signature":signer(canonical(body))}

def terminal_files(scope,grant,receipt,attestation,*,now):
    rs=verify_receipt(scope,grant,receipt,now=now)
    require(type(attestation) is dict and set(attestation)=={"body","signature"} and
            hx(attestation["signature"],128),"provenance envelope")
    b=attestation["body"];p=b["run"]
    require(set(b)=={"kind","run","scope_sha","seed_git_sha","receipt_sha","verifier_output_sha","formal_execution_authorized"} and
            b["kind"]=="REAL_DEV_TERMINAL_PROVENANCE" and b["scope_sha"]==scope["scope_sha"] and
            b["seed_git_sha"]==scope["seed_git_sha"] and b["receipt_sha"]==rs and
            b["verifier_output_sha"]==sha(canonical(receipt["body"])) and b["formal_execution_authorized"] is False and
            set(p)=={"run_id","attempt","runner_sha","executor_job","verifier_job"} and p["attempt"]==1 and hx(p["runner_sha"],40) and
            all(type(p[k]) is int and p[k]>0 for k in ("run_id","executor_job","verifier_job")) and p["executor_job"]!=p["verifier_job"],"provenance binding")
    try:Ed25519PublicKey.from_public_bytes(bytes.fromhex(PUBLIC_PIN)).verify(bytes.fromhex(attestation["signature"]),canonical(b))
    except (InvalidSignature,ValueError) as exc:raise ValueError("provenance signature") from exc
    prefix="real-dev/terminal/"+scope["run_id"]+"/"
    return {prefix+"receipt.json":canonical(receipt),prefix+"provenance.json":canonical(attestation)}

def publish_terminal(api,scope,grant,receipt,attestation,*,now):
    check_scope(scope,scope["code_sha"])
    exact_successor(api,BASE,scope["seed_git_sha"],{GENESIS:canonical(scope_seed_doc(scope))})
    files=terminal_files(scope,grant,receipt,attestation,now=now)
    return append(api,scope["seed_git_sha"],files,"Real DEV terminal evidence "+scope["run_id"])

def finish_candidate(api,pg,scope,grant,receipt,attestation,commit,*,now):
    files=terminal_files(scope,grant,receipt,attestation,now=now)
    exact_successor(api,BASE,scope["seed_git_sha"],{GENESIS:canonical(scope_seed_doc(scope))},current=False)
    exact_successor(api,scope["seed_git_sha"],commit,files)
    return finish(pg,scope,grant,receipt,commit,lambda s,c,raw:
                  c==commit and files["real-dev/terminal/"+s["run_id"]+"/receipt.json"]==raw and head(api)==c,now=now)
