"""Disabled formal runner binding: authenticated metadata and fixed role ports.
Executable helpers are for offline injected tests; __main__ always fails closed.
No workflow installed, records issued, secret read or connection on import.
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from dev_runtime_candidate import require, canonical, sha, pin_nonzero, CandidateError, scope_digest
from dev_runtime_identity import measure
from dev_formal_flow_candidate import REPO, ACTOR, WORKFLOW
from dev_analytical_candidate import DECISION, RECEIPT, PROVENANCE, ANCHOR
from dev_formal_hosted_composition_candidate import admit, check_hosted_jobs, dispatch_stage, JOBS
from dev_formal_ports_candidate import Binding, ROLE_SQL
from dev_formal_pg_candidate import bind_tls_candidate
from dev_formal_terminal_candidate import ReceiptAnchorCandidate
from dev_preflight_storage_port import bind_readonly
from dev_technical_hosted_runner_candidate import github_request, checked_ca

ROOT='/repos/'+REPO
# Reuse the already protected runner branch; distinct formal workflow and SHA.
BRANCH='experiment/asset-p1-d1-002-analytical-technical-runner'
P='03-componentes/24-asset/experimental/P1/D1-002'
RECORD_ROOT='archive/handoffs/asset/authorizations/'
OWNER=RECORD_ROOT+'ASSET_ANALYTICAL_FORMAL_OWNER.json'
FREEZE=RECORD_ROOT+'ASSET_ANALYTICAL_FORMAL_FREEZE.json'
SEED=RECORD_ROOT+'ASSET_ANALYTICAL_FORMAL_SEED.json'
DECISION_PATH='03-componentes/24-asset/experimental/P1/P1_D1_002_DEV_GAP_ADJUDICATION.json'
TERMINAL_PATH='real-dev/terminal/5b6da2721ab64fa39a79d9c6b7b0d100/'
LIVE_ENABLED=False


def record(call,path,commit,pin,*,limit=2*1024*1024):
    require(path in (OWNER,FREEZE,SEED,DECISION_PATH,TERMINAL_PATH+'receipt.json',
                     TERMINAL_PATH+'provenance.json') and pin_nonzero(commit,40)
            and pin_nonzero(pin),'fixed record identity')
    d=call('GET',ROOT+'/contents/'+path+'?ref='+commit)
    require(d.get('type')=='file' and d.get('path')==path and d.get('encoding')=='base64'
            and type(d.get('size')) is int and 0<d['size']<=limit,'record descriptor')
    raw=base64.b64decode(''.join(d['content'].splitlines()),validate=True)
    require(len(raw)==d['size'] and sha(raw)==pin,'record pin')
    obj=json.loads(raw)
    require(canonical(obj)==raw,'canonical record')
    return raw,obj


def checkout_head(root):
    return subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],
                                   stderr=subprocess.PIPE,timeout=15).decode().strip()


def toolchain(env,*,aws_path=None,command=subprocess.check_output):
    binary=Path(aws_path or shutil.which('aws') or '/nonexistent').resolve()
    require(binary.is_file() and os.access(binary,os.X_OK),'AWS executable')
    require(sys.version_info[:2]==(3,12) and sys.platform=='linux','interpreter platform')
    version=command([str(binary),'--version'],stderr=subprocess.PIPE,timeout=15).decode().strip().split()[0]
    require(re.fullmatch(r'aws-cli/[0-9]+\.[0-9]+\.[0-9]+',version) is not None,'AWS version')
    info={'python':sys.version.split()[0], 'aws_cli_version':version,
          'aws_binary_sha256':sha(binary.read_bytes()),'image':env.get('ImageVersion')}
    require(type(info['image']) is str and bool(info['image']),'runner image')
    return info,binary


def prepare(env,call,stage,*,now,head_reader=checkout_head,measure_fn=measure,tool_reader=toolchain):
    """Precheck may not read SQL, S3 or signer secrets. Future caller supplies
    independent protected variables, not workflow-dispatch inputs."""
    require(stage in JOBS and env.get('GITHUB_REPOSITORY')==REPO
            and env.get('GITHUB_REF')=='refs/heads/'+BRANCH
            and env.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
            and env.get('GITHUB_RUN_ATTEMPT')=='1'
            and env.get('GITHUB_JOB')==stage and env.get('GITHUB_ACTOR')==ACTOR
            and env.get('GITHUB_TRIGGERING_ACTOR')==ACTOR,'hosted context')
    runner=env['GITHUB_SHA'];rid=int(env['GITHUB_RUN_ID'])
    require(pin_nonzero(runner,40) and 0<rid<2**63,'runner identity')
    run=call('GET',ROOT+'/actions/runs/'+str(rid))
    require(run.get('id')==rid and run.get('head_sha')==runner and run.get('head_branch')==BRANCH
            and type(run.get('workflow_id')) is int and run.get('path')==WORKFLOW,'authenticated run')
    hist=call('GET',ROOT+'/actions/workflows/'+str(run['workflow_id'])+
              '/runs?event=workflow_dispatch&head_sha='+runner+'&per_page=100')
    require(hist.get('total_count')==1 and len(hist['workflow_runs'])==1
            and hist['workflow_runs'][0].get('id')==rid,'unique run')
    own,o=record(call,OWNER,env['CPS_FORMAL_OWNER_COMMIT'],env['CPS_FORMAL_OWNER_PIN'],limit=65536)
    freeze,_=record(call,FREEZE,env['CPS_FORMAL_FREEZE_COMMIT'],env['CPS_FORMAL_FREEZE_PIN'],limit=65536)
    _,seed=record(call,SEED,env['CPS_FORMAL_SEED_COMMIT'],env['CPS_FORMAL_SEED_PIN'],limit=65536)
    require(set(seed)=={'kind','owner_pin','freeze_pin','control','output','bindings','ca_path','ca_pin',
                        'expected_anchor_head','adjudication_commit','toolchain','inventory_path'}
            and seed['kind']=='FORMAL_DEV_SEED_ATTESTATION'
            and seed['owner_pin']==env['CPS_FORMAL_OWNER_PIN']
            and seed['freeze_pin']==env['CPS_FORMAL_FREEZE_PIN']
            and pin_nonzero(seed['expected_anchor_head'],40),'seed attestation')
    require(set(seed['bindings'])==set(ROLE_SQL) and all(set(v)=={'host','login','database'} for v in seed['bindings'].values()),
            'SQL role roster')
    root=Path(env['CPS_FORMAL_ASSEMBLY']).resolve()
    require(head_reader(root)==runner,'measured git HEAD')
    inv=seed['inventory_path']
    require(re.fullmatch(re.escape(P)+r'/ANALYTICAL_FORMAL_BUNDLE_CP[0-9]+_CANDIDATE\.json',inv) is not None,'inventory path')
    manifest=(root/inv).read_bytes()
    identity=measure_fn(manifest,env['CPS_FORMAL_BUNDLE_PIN'],root,runner)
    ca=checked_ca(root,seed,manifest)
    actual,binary=tool_reader(env)
    require(actual==seed['toolchain'],'toolchain drift')
    decision,_=record(call,DECISION_PATH,seed['adjudication_commit'],DECISION)
    receipt,_=record(call,TERMINAL_PATH+'receipt.json',ANCHOR,RECEIPT)
    provenance,_=record(call,TERMINAL_PATH+'provenance.json',ANCHOR,PROVENANCE)
    a=admit(o['scope'],own,env['CPS_FORMAL_OWNER_PIN'],now,run,
            identity=identity,freeze=freeze,freeze_pin=env['CPS_FORMAL_FREEZE_PIN'],
            decision=decision,receipt=receipt,provenance=provenance,
            control_seed=seed['control'],output_seed=seed['output'])
    j=call('GET',ROOT+'/actions/runs/'+str(rid)+'/attempts/1/jobs?per_page=100')
    jobs={'total_count':j['total_count'],'jobs':[{'run_attempt':1}|x for x in j['jobs']]}
    check_hosted_jobs(a,stage,jobs)
    return a,seed,jobs,{'decision':decision,'receipt':receipt,'provenance':provenance},ca,binary


def needs_metadata(env,stage):
    d=json.loads(env['CPS_FORMAL_NEEDS_JSON'])
    require(type(d) is dict and set(d)==set(JOBS[stage][0]),'needs map')
    out={}
    for name,v in d.items():
        raw=v.get('outputs',{}).get('payload')
        require(v.get('result')=='success' and type(raw) is str and 0<len(raw)<=32768,'needs evidence')
        out[name]=json.loads(raw)
    return out


def role_provider(env,activation,seed,stage,metadata,ca,binary,*,request_factory=github_request,
                  sql_binder=bind_tls_candidate,storage_binder=bind_readonly,connect=None):
    """Scoped, lazy credential construction. Caller must dispatch only after prepare.
    S3 factory is not constructed until exact durable claim/terminal binding.
    No actual credential value is printed, returned as metadata, or persisted."""
    def provide(role):
        require(role in JOBS[stage][1],'stage capability')
        if role=='github_read':
            return ReceiptAnchorCandidate(request_factory(env['GH_TOKEN']),activation['signer_public'])
        if role=='git_publisher':
            return ReceiptAnchorCandidate(request_factory(env['GH_TOKEN'],writer=True),activation['signer_public'])
        if role=='runtime_signer':
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            raw=bytes.fromhex(env['CPS_FORMAL_SIGNER_HEX']);require(len(raw)==32,'signer')
            sk=Ed25519PrivateKey.from_private_bytes(raw)
            require(sk.public_key().public_bytes_raw().hex()==activation['signer_public'],'signer identity')
            return sk.sign
        if role=='prepared_s3_ro':
            require(stage in ('result_write','review_write'),'RO stage')
            return lambda:storage_binder(metadata['decision'],json.loads(env['CPS_FORMAL_S3_RO_JSON']),str(binary))
        require(role in ROLE_SQL,'SQL role')
        b=seed['bindings'][role]
        driver=connect
        if driver is None:
            import psycopg
            require(psycopg.pq.__impl__=='binary','hash-locked binary driver')
            driver=psycopg.connect
        return sql_binder(Binding(role,b['login'],b['database']),b['host'],
            json.loads(env['CPS_FORMAL_SQL_JSON']),ca,seed['ca_pin'],connect=driver,environment=env)
    return provide


def execute_candidate(env,stage,*,now,call,precheck=False,prepare_fn=prepare,provider_factory=role_provider):
    """Offline-testable host path. Compute job never emits private packet.
    Delivery job only verifies narrow scoped read; actual owner delivery is a
    separate private connector invocation. Do not claim owner received it."""
    a,seed,jobs,metadata,ca,binary=prepare_fn(env,call,stage,now=now)
    if precheck:return {'status':'ADMISSION_PASS_NO_ROLE_CREDENTIAL'}
    if stage=='admit':
        return {'scope_sha':scope_digest(a['scope']),'approval_sha':a['evidence']['approval_sha']}
    needs=needs_metadata(env,stage)
    provider=provider_factory(env,a,seed,stage,metadata,ca,binary)
    # The packet exists in PostgreSQL already. The hosted role performs exact
    # readback only; no public download/log/artifact; packet discarded here.
    def readiness_only(packet,verified):
        require(sha(canonical(packet))==verified['packet_sha256'],'packet readback')
        return verified['packet_sha256']
    out=dispatch_stage(a,stage,needs,jobs,provider,source_metadata=metadata,
                 expected_anchor_head=seed['expected_anchor_head'],private_delivery=readiness_only)
    if stage=='delivery' and out.get('status')=='PENDING_HUMAN_REVIEW':
        out=out|{'status':'READY_FOR_PRIVATE_OWNER_DELIVERY'}
    require(len(canonical(out))<=32768,'metadata output bound')
    return out


def live_entry(env=None,command=None):
    # Default disabled. This variable alone never authorizes execution: it
    # only permits the precheck against actual hosted run, independent pinned
    # Freeze/owner/seed and checked job capabilities. No active workflow or
    # such records/activation value are issued by this candidate.
    require(env is not None and env.get('CPS_FORMAL_ACTIVATION')=='AUTHORIZED_ONCE'
            and command in ('precheck','stage'),
            'FORMAL_HOSTED_BINDING_DISABLED_PENDING_FREEZE_AND_AUTHORIZATION')
    stage=env['GITHUB_JOB']
    out=execute_candidate(env,stage,now=int(time.time()),call=github_request(env['GH_TOKEN']),
                          precheck=command=='precheck')
    if command=='stage':
        raw=canonical(out).decode().strip()
        require(len(raw)<=32768 and '\n' not in raw,'metadata output')
        with open(env['GITHUB_OUTPUT'],'a',encoding='utf-8') as f:f.write('payload='+raw+'\n')
    print('FORMAL HOSTED STAGE PASS: '+stage)


if __name__=='__main__':
    try:
        require(len(sys.argv)==2,'hosted command')
        live_entry(os.environ,sys.argv[1])
    except Exception:
        print('FORMAL_HOSTED_STOP',file=sys.stderr)
        sys.exit(1)
