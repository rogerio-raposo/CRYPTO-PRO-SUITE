"""CP79 strictly inactive recovery candidate. No branch creation, SQL or live entry.

Use existing repository/roles/SQL/S3 with a new logical scope, not replay.
The proposed attempt-specific anchor is fixed in code; a future release must
bind it and the actual workflow into the code digest and obtain owner approval.
"""
import lifecycle_candidate as life
import production_ports as ports
import real_dev_acquirer as a
import real_dev_transport_v2 as transport
from diagnostic_codes_v2 import RequestProgress
from real_dev_contract import require
from source_contract import canonical,sha
from pathlib import Path

OLD_EPOCH="REAL-DEV-20261230-01"
OLD_RUN="97a2008cf03d49cdbc770db0d3c92e0a"
OLD_GENESIS="bd33025b4fe291b03bd9ea39cedc41e4a0774d98"
NEXT_ANCHOR="experiment/asset-p1-d1-002-realdev-anchor-02"
BASE=life.BASE
ROOT=Path(__file__).resolve().parent
FILES=("real_dev_transport_v2.py","diagnostic_codes_v2.py","retry_candidate_v2.py")

def candidate_digest(root=ROOT):
    # Candidate component only; not the future composite workflow digest.
    return sha(canonical({x:sha((root/x).read_bytes()) for x in FILES}))

def new_scope(scope,code_sha):
    a.check_scope(scope,code_sha)
    require(scope["epoch_id"]!=OLD_EPOCH and scope["run_id"]!=OLD_RUN and
            scope["seed_git_sha"] not in (OLD_GENESIS,"0"*40),"consumed or unpublished scope")
    return scope

def next_anchor_request(request):
    require(callable(request),"anchor request")
    old_read=ports.ROOT+"/git/ref/heads/"+life.BRANCH
    old_write=ports.ROOT+"/git/refs/heads/"+life.BRANCH
    next_read=ports.ROOT+"/git/ref/heads/"+NEXT_ANCHOR
    next_write=ports.ROOT+"/git/refs/heads/"+NEXT_ANCHOR
    def route(method,path,body):
        # Existing ports still validate exact routes and non-force CAS payload.
        # Redirect only the fixed internal alias, never arbitrary branches.
        if path==old_read:
            require(method=="GET" and body is None,"anchor read")
            return request(method,next_read,None)
        if path==old_write:
            require(method=="PATCH" and type(body) is dict and set(body)=={"sha","force"} and
                    a.hx(body["sha"],40) and body["force"] is False,"anchor non-force CAS")
            return request(method,next_write,body)
        require(not path.startswith(ports.ROOT+"/git/ref/") and
                not path.startswith(ports.ROOT+"/git/refs/"),"unexpected anchor ref")
        return request(method,path,body)
    return route

def candidate_bind(stage,*,scope,code_sha,request,bind=ports.bind):
    new_scope(scope,code_sha)
    p=bind(stage,request=next_anchor_request(request))
    # Only the executor transport changes. Existing role/port constraints stay.
    if stage=="execute":
        require(set(p)=={"api","pg","aws","transport"},"executor ports")
        return p|{"transport":RequestProgress(transport.bounded_get_candidate)}
    require("transport" not in p,"unexpected transport")
    return p

def live_entry(*args,**kwargs):
    raise RuntimeError("CP79_INACTIVE_NO_AUTHORIZED_RETRY")
