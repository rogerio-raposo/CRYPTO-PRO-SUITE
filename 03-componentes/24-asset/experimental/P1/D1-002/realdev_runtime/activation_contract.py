"""Fail-closed candidate for independently pinned authorization and budget evidence.
The workflow must receive pins from the governance control plane, NOT the dispatch
payload or the executor. This module verifies integrity, not human attribution.
No live pin provider, approval record, market work, or network on import.
"""
import json
from dataclasses import dataclass
from source_contract import canonical,sha
from real_dev_contract import require
import real_dev_acquirer as a
from production_stages import RunContext

STAGES=("admin_seed","issue","execute","verify","sign","publish","finish")
PATHS={"approval":"real-dev/activation/owner-approval.json",
       "activation":"real-dev/activation/run-binding.json",
       "budget":"real-dev/activation/budget.json"}
MAX_BUDGET_AGE=900  # refresh immediately before acquisition

@dataclass(frozen=True)
class Pin:
    commit:str
    digest:str
    def __post_init__(self):
        require(a.hx(self.commit,40) and self.commit!="0"*40 and a.hx(self.digest,64),"independent evidence pin")

def read_record(reader,pin,kind):
    require(type(pin) is Pin and callable(reader) and kind in PATHS,"pinned evidence reader")
    raw=reader(pin.commit,PATHS[kind])
    require(type(raw) is bytes and 0<len(raw)<=16384 and sha(raw)==pin.digest,"evidence bytes")
    doc=json.loads(raw)
    require(type(doc) is dict and canonical(doc)==raw,"canonical evidence")
    return doc

def bound(scope,ctx):
    require(type(ctx) is RunContext,"run context")
    a.check_scope(scope,ctx.code_sha)
    return dict(scope_sha=scope["scope_sha"],runner_sha=ctx.runner_sha,code_sha=ctx.code_sha)

def approval(reader,pin,scope,ctx,now):
    d=read_record(reader,pin,"approval")
    expected=bound(scope,ctx)|dict(kind="OWNER_APPROVAL_RECORDED",decision="APPROVE_REAL_DEV_PREPARATION",
        formal_execution_authorized=False,stages=list(STAGES),plan_sha=scope["plan_sha"],eligibility_sha=scope["eligibility_sha"])
    require(set(d)==set(expected)|{"decision_reference","issued_at","expires_at"} and
        all(d[k]==v for k,v in expected.items()),"approval scope")
    require(isinstance(d["decision_reference"],str) and 0<len(d["decision_reference"])<=256 and
        type(now) is type(d["issued_at"]) is type(d["expires_at"]) is int and
        d["issued_at"]<=now<d["expires_at"] and d["expires_at"]-d["issued_at"]<=86400,"approval validity")
    return d

def gate_reader(reader,approval_pin,activation_pin,clock):
    def gate(stage,scope,ctx):
        now=clock()
        approval(reader,approval_pin,scope,ctx,now)
        require(stage in STAGES and scope["seed_git_sha"]!="0"*40,"approved stage/seed")
        d=read_record(reader,activation_pin,"activation")
        expected=bound(scope,ctx)|dict(kind="RUN_BINDING",approval_commit=approval_pin.commit,
          approval_sha=approval_pin.digest,seed_git_sha=scope["seed_git_sha"],
          github_run_id=ctx.github_run_id,github_run_attempt=1,formal_execution_authorized=False)
        require(d==expected,"exact activation binding")
        return dict(stage=stage,scope_sha=scope["scope_sha"],seed_git_sha=scope["seed_git_sha"],
          runner_sha=ctx.runner_sha,github_run_id=ctx.github_run_id,code_sha=ctx.code_sha,
          formal_execution_authorized=False,approval_evidence_sha=activation_pin.digest)
    return gate

def budget_reader(reader,pin,gate,clock):
    def budget(scope,ctx):
        gate("execute",scope,ctx)
        d=read_record(reader,pin,"budget")
        expected=bound(scope,ctx)|dict(kind="FREE_BUDGET_OBSERVATION",github_run_id=ctx.github_run_id,
           seed_git_sha=scope["seed_git_sha"],control_project="polished-cherry-87414922",
           dev_project="mute-paper-13705620",source="AUTHENTICATED_CONSOLE_OBSERVATION",
           github_actions_limit_cents=0,github_actions_spent_cents=0,github_actions_paid_usage_blocked=True)
        require(set(d)==set(expected)|{"observed_at","plan","egress_available","object_storage_available"} and
          all(d[k]==v for k,v in expected.items()),"budget evidence binding")
        now=clock()
        require(type(now) is type(d["observed_at"]) is int and 0<=now-d["observed_at"]<=MAX_BUDGET_AGE,"stale budget")
        b={k:d[k] for k in ("plan","egress_available","object_storage_available")}
        b["paid_spend_blocked"]=True
        a.check_budget(b)
        return b
    return budget

def github_record_reader(request):
    """Fixed same-repository immutable content GET; no approval pin from Git."""
    import base64
    import production_ports as ports
    def read(commit,path):
        require(a.hx(commit,40) and path in PATHS.values(),"activation read route")
        d=request("GET",ports.ROOT+"/contents/"+path+"?ref="+commit,None)
        require(d.get("type")=="file" and d.get("path")==path and d.get("encoding")=="base64" and
          type(d.get("size")) is int and 0<d["size"]<=16384,"activation blob metadata")
        raw=base64.b64decode("".join(d["content"].splitlines()),validate=True)
        require(len(raw)==d["size"],"activation blob size")
        return raw
    return read
