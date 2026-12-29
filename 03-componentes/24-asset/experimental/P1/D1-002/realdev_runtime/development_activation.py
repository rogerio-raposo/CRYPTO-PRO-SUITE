"""CP76 development-only approval contract; no live entry, network or signing.
One canonical record replaces the independent governance capsule and mailbox.
The operator must supply an independently confirmed immutable record pin.
The trusted owner/maintainer boundary is explicit; hashes do not prove consent.
"""
import json
from source_contract import canonical,sha,ContractError
from real_dev_contract import require
import real_dev_acquirer as a
import activation_contract as ac
import lifecycle_candidate as life
from production_stages import RunContext

PATH="real-dev/activation/development-approval.json"
OWNER="rogerio-raposo"
LIVE_ENABLED=False

def record(reader,pin,ctx,now):
    require(type(pin) is ac.Pin and callable(reader) and type(ctx) is RunContext,"approval pin/context")
    raw=reader(pin.commit,PATH)
    require(type(raw) is bytes and 0<len(raw)<=16384 and sha(raw)==pin.digest,"approval bytes")
    try:d=json.loads(raw)
    except (ValueError,TypeError) as exc:raise ContractError("approval JSON") from exc
    require(type(d) is dict and canonical(d)==raw,"canonical approval")
    keys={"kind","decision","decision_reference","scope","runner_sha","code_sha","stages",
          "issued_at","expires_at","formal_execution_authorized","budget"}
    require(set(d)==keys and d["kind"]=="OWNER_APPROVAL_RECORDED" and
            d["decision"]=="APPROVE_REAL_DEV_PREPARATION" and
            d["formal_execution_authorized"] is False and d["runner_sha"]==ctx.runner_sha and
            d["code_sha"]==ctx.code_sha and d["stages"]==list(ac.STAGES),"approval binding")
    require(type(d["decision_reference"]) is str and 0<len(d["decision_reference"].strip())<=256 and
            type(now) is type(d["issued_at"]) is type(d["expires_at"]) is int and
            d["issued_at"]<=now<d["expires_at"] and d["expires_at"]-d["issued_at"]<=86400,"approval validity")
    scope=a.check_scope(d["scope"],ctx.code_sha)
    require(scope["seed_git_sha"]!="0"*40,"published genesis required")
    return d

def run_identity(run,ctx):
    require(type(run) is dict and type(run.get("actor")) is dict and
            type(run.get("repository")) is dict and type(run.get("id")) is int and
            run["id"]==ctx.github_run_id and type(run.get("run_attempt")) is int and run["run_attempt"]==1 and
            run.get("event")=="workflow_dispatch" and run.get("head_sha")==ctx.runner_sha and
            run.get("head_branch")==life.RUNNER_BRANCH and
            type(run.get("path")) is str and run["path"].split("@")[0]==life.WORKFLOW and
            run["repository"].get("full_name")==life.REPO and run["actor"].get("login")==OWNER,
            "trusted dispatch identity")

def activate(reader,pin,ctx,clock,run_reader):
    """All stages independently read same immutable approval; trusted run API
    is injected, not an input record. Existing atomic claim uses scope logical
    run_id, not GitHub run_id. A second dispatch cannot imply a new logical ID.
    No claim of independent platform enforcement against repo administrators.
    """
    require(callable(clock) and callable(run_reader),"approval dependency")
    d=record(reader,pin,ctx,clock())
    run_identity(run_reader(ctx),ctx)
    scope=d["scope"]
    def gate(stage,s,c):
        require(c==ctx and stage in ac.STAGES and s==scope,"stage/scope/run binding")
        current=record(reader,pin,c,clock())
        require(current["scope"]==s,"approval scope")
        run_identity(run_reader(c),c)
        return dict(stage=stage,scope_sha=s["scope_sha"],seed_git_sha=s["seed_git_sha"],
                    runner_sha=c.runner_sha,github_run_id=c.github_run_id,code_sha=c.code_sha,
                    formal_execution_authorized=False,approval_evidence_sha=pin.digest)
    def budget(s,c):
        gate("execute",s,c)
        b=d["budget"]
        expected=dict(kind="FREE_BUDGET_OBSERVATION",source="AUTHENTICATED_CONSOLE_OBSERVATION",
                     control_project="polished-cherry-87414922",dev_project="mute-paper-13705620",
                     github_actions_limit_cents=0,github_actions_spent_cents=0,github_actions_paid_usage_blocked=True)
        require(type(b) is dict and set(b)==set(expected)|{"observed_at","plan","egress_available","object_storage_available"} and
                all(type(b[k]) is type(v) and b[k]==v for k,v in expected.items()),"budget evidence")
        now=clock()
        require(type(b["observed_at"]) is type(now) is int and 0<=now-b["observed_at"]<=ac.MAX_BUDGET_AGE,"stale budget")
        result={k:b[k] for k in ("plan","egress_available","object_storage_available")}
        result["paid_spend_blocked"]=True
        a.check_budget(result)
        return result
    return scope,gate,budget

def live_entry(*args,**kwargs):
    raise ContractError("DEVELOPMENT_ACTIVATION_CANDIDATE_DISABLED")
