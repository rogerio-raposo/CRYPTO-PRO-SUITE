"""Real-DEV stage composition candidate; no deployed entry or credential loading.
Each stage receives only its specific injected port. The caller must provide a
trusted approval/budget provenance gate from the future authorized workflow.
No default gate, network, subprocess, or live entry point in this module.
"""
from dataclasses import dataclass
from source_contract import canonical,sha,ContractError,validate_eligibility
from real_dev_contract import require
import real_dev_acquirer as a
import real_dev_runtime as r
import lifecycle_candidate as life

@dataclass(frozen=True)
class RunContext:
    runner_sha:str
    github_run_id:int
    code_sha:str
    def __post_init__(self):
        require(a.hx(self.runner_sha,40) and type(self.github_run_id) is int and self.github_run_id>0 and a.hx(self.code_sha,64),"context identity")

def role_port(pg,allowed):
    def limited(role,query):
        require(role in allowed and isinstance(query,str) and 0<len(query)<=2*1024*1024,"SQL stage role/size")
        return pg(role,query)
    return limited

def storage_port(aws,mode):
    allowed={"RW":{"list-objects-v2","put-object"},"RO":{"list-objects-v2","get-object"}}[mode]
    def limited(actual,args):
        require(actual==mode and type(args) is list and len(args)>=2 and args[0]=="s3api" and args[1] in allowed,"S3 stage role")
        return aws(actual,args)
    return limited

def read_anchor(api):
    def ro(method,path,body):
        require(method=="GET" and body is None,"anchor read-only")
        return api(method,path,None)
    return ro

def checked_gate(gate,stage,scope,ctx):
    # A caller-provided boolean or a dispatch input is NOT an authorization.
    # No default production gate exists. Contract requires independently
    # verified evidence of explicit owner approval, exact scope/run pins and
    # allowed stage. Tests inject a mock evidence reader only.
    require(callable(gate),"trusted approval evidence reader required")
    e=gate(stage,scope,ctx)
    expected={"stage":stage,"scope_sha":scope["scope_sha"],"seed_git_sha":scope["seed_git_sha"],
              "runner_sha":ctx.runner_sha,"github_run_id":ctx.github_run_id,"code_sha":ctx.code_sha,
              "formal_execution_authorized":False}
    require(type(e) is dict and set(e)==set(expected)|{"approval_evidence_sha"} and all(e[k]==v for k,v in expected.items()) and
            a.hx(e["approval_evidence_sha"],64),"approval evidence binding")
    return e["approval_evidence_sha"]

def context(scope,ctx):
    require(type(ctx) is RunContext,"run context")
    a.check_scope(scope,ctx.code_sha)
    require(scope["seed_git_sha"]!="0"*40,"unpublished seed")
    return scope

def guard(gate,stage,scope,ctx,api):
    context(scope,ctx);checked_gate(gate,stage,scope,ctx)
    ro=read_anchor(api)
    life.exact_successor(ro,life.BASE,scope["seed_git_sha"],{life.GENESIS:canonical(r.scope_seed_doc(scope))})
    return lambda c,p:life.read_blob(ro,c,p)

def seed_plan(scope,ctx):
    """Administrator-facing draft only; no real append, SQL or signer."""
    require(type(ctx) is RunContext and scope["seed_git_sha"]=="0"*40,"unpublished scope")
    a.check_scope(scope,ctx.code_sha)
    return canonical(r.scope_seed_doc(scope))

def admin_seed_text(scope,ctx,api,*,gate):
    """After separately approved genesis publication; return SQL, never execute."""
    guard(gate,"admin_seed",scope,ctx,api)
    return r.seed_sql(scope)

def issue_stage(scope,ctx,api,pg,signer,*,gate,now,expires):
    read=guard(gate,"issue",scope,ctx,api)
    return r.issue(role_port(pg,{"authority"}),scope,signer,read,now=now,expires=expires,code_sha=ctx.code_sha)

def execute_stage(scope,grant,ctx,api,pg,aws,transport,eligibility,*,gate,budget_reader,wall,mono):
    read=guard(gate,"execute",scope,ctx,api)
    validate_eligibility(eligibility)
    a.check_grant(scope,grant,wall())
    # Future trusted budget_reader must provide a fresh verified snapshot;
    # this stage accepts no budget dispatch input or implicit Free assumption.
    require(callable(budget_reader),"trusted budget reader required")
    budget=budget_reader(scope,ctx);a.check_budget(budget)
    sql=role_port(pg,{"claim","dev_ingest"})
    store=r.Storage(sql,storage_port(aws,"RW"),scope,"RW")
    authority=r.Authority(sql,read)
    result=a.acquire_candidate(scope=scope,grant=grant,code_sha=ctx.code_sha,eligibility=eligibility,authority=authority,
            storage=store,transport=transport,budget=budget,wall=wall,mono=mono)
    a.check_grant(scope,grant,wall())
    # Abort metadata commit if the independently anchored genesis moved.
    guard(gate,"execute",scope,ctx,api)
    r.persist(sql,scope,result)
    # Return only identity/digests, not market object bytes or secrets.
    return {"run_id":scope["run_id"],"scope_sha":scope["scope_sha"],"claim_head":result["claim_head"],
            "manifest_sha":result["manifest_sha256"],"raw_bytes":result["raw_bytes"],"prepared_bytes":result["prepared_bytes"],
            "formal_execution_authorized":False}

def verify_stage(scope,grant,ctx,api,pg,aws,eligibility,executor_evidence,*,gate,wall):
    read=guard(gate,"verify",scope,ctx,api)
    sql=role_port(pg,{"control_verify","dev_verify"})
    store=r.Storage(sql,storage_port(aws,"RO"),scope,"RO")
    verified=r.reconcile(sql,store,scope,grant,eligibility,read,now=wall())
    # Exact independently reconstructed identity, including bytes. Not trusting
    # executor metadata for verification, only cross-checking the evidence.
    expected={k:verified[k] for k in ("run_id","scope_sha","claim_head","manifest_sha","raw_bytes","prepared_bytes","formal_execution_authorized")}
    require(executor_evidence==expected,"executor/verifier mismatch")
    a.check_grant(scope,grant,wall());guard(gate,"verify",scope,ctx,api)
    return verified

def sign_stage(scope,grant,ctx,api,verified,needs_digest,signer,run_metadata,*,gate,now):
    guard(gate,"sign",scope,ctx,api)
    require(callable(run_metadata),"trusted run/jobs reader")
    run,jobs=run_metadata(ctx)
    # Actual signer belongs to authority, not terminal publisher.
    return life.terminal_candidate(scope,grant,verified,run,jobs,needs_digest,signer,
                                  runner_sha=ctx.runner_sha,run_id=ctx.github_run_id,now=now)

def publish_stage(scope,grant,ctx,api,receipt,attestation,run_metadata,*,gate,now):
    guard(gate,"publish",scope,ctx,api)
    require(callable(run_metadata),"trusted run/jobs reader")
    run,jobs=run_metadata(ctx)
    provenance=life.validate_run(run,jobs,runner_sha=ctx.runner_sha,run_id=ctx.github_run_id)
    require(attestation["body"]["run"]==provenance,"publisher run binding")
    # No signer or SQL port in this stage.
    return life.publish_terminal(api,scope,grant,receipt,attestation,now=now)

def finish_stage(scope,grant,ctx,api,pg,receipt,attestation,commit,run_metadata,*,gate,now):
    context(scope,ctx);checked_gate(gate,"finish",scope,ctx)
    require(callable(run_metadata),"trusted run/jobs reader")
    run,jobs=run_metadata(ctx)
    provenance=life.validate_run(run,jobs,runner_sha=ctx.runner_sha,run_id=ctx.github_run_id)
    require(attestation["body"]["run"]==provenance,"finish run binding")
    # Independent read-only anchor and SQL authority; never publisher token.
    return life.finish_candidate(read_anchor(api),role_port(pg,{"authority"}),scope,grant,receipt,attestation,commit,now=now)

def live_entry(*args,**kwargs):
    raise ContractError("REALDEV_STAGE_CANDIDATE_DISABLED_NO_TRUSTED_APPROVAL_OR_LIVE_WORKFLOW")
