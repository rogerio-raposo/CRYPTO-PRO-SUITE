"""Inactive hosted wrapper for the artificial-only validation.
Not a workflow entry until a separately approved, pinned runner/owner record
and seed attestation are published. Never reads S3 and has no formal entry.
"""
import base64
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path
from dev_runtime_candidate import require,canonical,sha,pin_nonzero,CandidateError
from dev_runtime_identity import measure
from dev_formal_pg_candidate import bind_tls_candidate
from dev_formal_ports_candidate import Binding, CLAIM, PUBLISH, _evidence_values
from dev_formal_terminal_candidate import ReceiptAnchorCandidate
import dev_hosted_validation_candidate as h

ROOT='/repos/'+h.REPO
OWNER_PATH='archive/handoffs/asset/authorizations/ASSET_ANALYTICAL_TECHNICAL_OWNER.json'
SEED_PATH='archive/handoffs/asset/authorizations/ASSET_ANALYTICAL_TECHNICAL_SEED.json'
CA_PATH='03-componentes/24-asset/experimental/P1/D1-002/ANALYTICAL_CA_CERTIFI_2026_11_20.pem'
BUNDLE_PATH='03-componentes/24-asset/experimental/P1/D1-002/ANALYTICAL_FORMAL_BUNDLE_CP123_CANDIDATE.json'

# Static diagnostic vocabulary: no arbitrary values, exception text, SQL,
# environment content, host, database, login, or tracebacks enter the log.
class Diagnostic:
    operations=frozenset(('COMMAND','ADMISSION','NEEDS','ROLE_BINDING','WRONG_SCOPE_NEGATIVE',
                          'CAP_NEGATIVE','PRIMARY','DUPLICATE_NEGATIVE','OUTPUT'))
    phases=frozenset(('COMMAND','ADMISSION','NEEDS','DRIVER','SQL_BINDING','SQL_SECRET_JSON',
        'SIGNER','ANCHOR','PROTOCOL_BEFORE_SQL','PROTOCOL_AFTER_SQL','NEGATIVE_ASSERTION',
        'SQL_HOST_BINDING','SQL_SECRET_IDENTITY','SQL_ENV_OVERRIDE','SQL_CA','SQL_FIXED_QUERY',
        'SQL_CONNECT','SQL_TRANSACTION','SQL_IDENTITY_QUERY','SQL_SESSION_IDENTITY',
        'SQL_TLS_EVIDENCE','SQL_EXECUTE','SQL_RESULT_SHAPE','SQL_COMMIT','SQL_READ_ROLLBACK',
        'SQL_ROLLBACK_FAILURE','SQL_CLOSE_FAILURE','OUTPUT'))
    states=frozenset(('P0001','23505','28P01','28000','08001','08004','08006','08003','08007',
        '42501','42883','42804','22P02','57014','53300','57P01','57P03','53000','55P03',
        '40001','40P01','23514','23503','22023','25006','3D000'))
    @staticmethod
    def safe(value,allowed):
        return value if type(value) is str and value in allowed else 'UNKNOWN'
    @classmethod
    def sqlstate(cls,exc):
        try:state=getattr(exc,'sqlstate',None)
        except Exception:return 'OTHER'
        return 'NONE' if state is None else state if type(state) is str and state in cls.states else 'OTHER'
    def __init__(self,stage=None):
        self.stage=self.safe(stage,h.JOBS)
        self.start('COMMAND','COMMAND')
    def start(self,operation,phase):
        self.operation=self.safe(operation,self.operations)
        self.mark(phase)
        self.negative='NONE'
        self.state='NONE'
    def mark(self,phase):
        self.phase=self.safe(phase,self.phases)
    def failure(self,exc):
        state=self.state if self.state!='NONE' else self.sqlstate(exc)
        return ('ARTIFICIAL TECHNICAL STAGE FAILED stage='+self.safe(self.stage,h.JOBS)
             +' operation='+self.safe(self.operation,self.operations)
             +' phase='+self.safe(self.phase,self.phases)
             +' sqlstate='+self.safe(state,self.states|{'NONE','OTHER'})
             +' negative='+self.safe(self.negative,{'NONE','UNEXPECTED_REJECTION','NEGATIVE_ACCEPTED'}))

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def github_request(token,*,writer=False,opener=None):
    require(type(token) is str and 0<len(token)<=4096,'GitHub token')
    opener=opener or urllib.request.build_opener(urllib.request.ProxyHandler({}),_NoRedirect())
    def call(method,path,data=None):
        require(type(path) is str and path.startswith(ROOT+'/') and '..' not in path.split('/')
                and re.fullmatch(r'/[A-Za-z0-9_./?=&-]+',path)
                and (method=='GET' or writer and method in ('POST','PATCH')),'Git API route')
        # Publisher only gets mutation methods required by the anchor adapter.
        if method!='GET':
            require((method=='POST' and path in (ROOT+'/git/trees',ROOT+'/git/commits'))
                    or (method=='PATCH' and path==ROOT+'/git/refs/heads/experiment/asset-p1-d1-002-analytical-receipts'),
                    'Git mutation route')
        req=urllib.request.Request('https://api.github.com'+path,method=method,
            data=None if data is None else canonical(data),headers={'Authorization':'Bearer '+token,
            'Accept':'application/vnd.github+json','Content-Type':'application/json','X-GitHub-Api-Version':'2022-11-28'})
        with opener.open(req,timeout=20) as res:
            raw=res.read(2*1024*1024+1)
        require(len(raw)<=2*1024*1024,'Git response bound')
        return json.loads(raw)
    return call

def _record(call,path,commit,pin):
    require(pin_nonzero(commit,40) and pin_nonzero(pin) and path in (OWNER_PATH,SEED_PATH),'canonical record pins')
    r=call('GET',ROOT+'/contents/'+path+'?ref='+commit)
    require(r.get('type')=='file' and r.get('path')==path and r.get('encoding')=='base64'
            and type(r.get('size')) is int and 0<r['size']<=65536,'canonical record descriptor')
    raw=base64.b64decode(''.join(r['content'].splitlines()),validate=True)
    require(len(raw)==r['size'] and sha(raw)==pin,'canonical record bytes')
    d=json.loads(raw);require(canonical(d)==raw,'canonical record')
    return raw,d

def checked_ca(root,seed,manifest):
    # The checked-in trust bundle is immutable candidate input, not a guess
    # about the ephemeral hosted system certificate store.
    path=root/CA_PATH
    require(seed['ca_path']==CA_PATH and pin_nonzero(seed['ca_pin'])
            and json.loads(manifest)['files'].get(CA_PATH)==seed['ca_pin']
            and path.resolve()==path and path.is_file()
            and sha(path.read_bytes())==seed['ca_pin'],'technical CA identity')
    return path

def prepare(env,call,stage):
    """No SQL, signer or publisher secret is read during this phase."""
    require(stage in h.JOBS and env.get('GITHUB_REPOSITORY')==h.REPO
            and env.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and env.get('GITHUB_RUN_ATTEMPT')=='1'
            and env.get('GITHUB_JOB')==stage and env.get('GITHUB_ACTOR')==h.ACTOR,'hosted context')
    rid=int(env['GITHUB_RUN_ID']);require(0<rid<2**63,'run id')
    run=call('GET',ROOT+'/actions/runs/'+str(rid))
    require(run.get('id')==rid and run.get('head_sha')==env['GITHUB_SHA'],'run context')
    own,rec=_record(call,OWNER_PATH,env['CPS_TECH_OWNER_COMMIT'],env['CPS_TECH_OWNER_PIN'])
    _,seed=_record(call,SEED_PATH,env['CPS_TECH_SEED_COMMIT'],env['CPS_TECH_SEED_PIN'])
    require(set(seed)=={'kind','owner_pin','control','output','bindings','ca_path','ca_pin'}
            and seed['kind']=='ARTIFICIAL_TECHNICAL_SEED_ATTESTATION'
            and seed['owner_pin']==env['CPS_TECH_OWNER_PIN'],'seed attestation')
    root=Path(env['CPS_TECH_ASSEMBLY']).resolve()
    manifest=(root/BUNDLE_PATH).read_bytes()
    identity=measure(manifest,env['CPS_TECH_BUNDLE_PIN'],root,env['GITHUB_SHA'])
    checked_ca(root,seed,manifest)
    a=h.admit(own,env['CPS_TECH_OWNER_PIN'],rec['scope'],identity,run,int(time.time()),seed['control'],seed['output'])
    jobs=call('GET',ROOT+'/actions/runs/'+str(rid)+'/attempts/1/jobs?per_page=100')
    # The fixed attempt route establishes attempt 1 if a provider omits the
    # redundant per-job attribute. A conflicting explicit attribute is denied.
    jobs={'total_count':jobs['total_count'],'jobs':[{'run_attempt':1}|x for x in jobs['jobs']]}
    h.check_jobs(a,stage,jobs)
    return a,seed,jobs

def _needs(env,stage):
    d=json.loads(env['CPS_TECH_NEEDS_JSON'])
    require(type(d) is dict and set(d)==set(h.JOBS[stage][0]),'needs map')
    out={}
    for n,x in d.items():
        require(x.get('result')=='success' and type(x.get('outputs',{}).get('payload')) is str
                and len(x['outputs']['payload'])<=32768,'needs job result')
        out[n]=json.loads(x['outputs']['payload'])
    return out

def _expect_sql_denied(fn,state,message=None,*,diagnostic=None):
    try:fn()
    except Exception as exc:
        matched=getattr(exc,'sqlstate',None)==state and (message is None or
            getattr(getattr(exc,'diag',None),'message_primary',None)==message)
        if not matched and diagnostic is not None:
            diagnostic.state=diagnostic.sqlstate(exc)
            diagnostic.negative='UNEXPECTED_REJECTION'
        require(matched,'unexpected negative SQL result')
        return
    if diagnostic is not None:
        diagnostic.negative='NEGATIVE_ACCEPTED'
        diagnostic.mark('NEGATIVE_ASSERTION')
    raise CandidateError('negative SQL operation unexpectedly succeeded')

def execute(env,stage,*,precheck=False,diagnostic=None):
    d=diagnostic or Diagnostic(stage)
    d.start("ADMISSION","ADMISSION")
    # Actual request construction occurs only inside the future separately
    # authorized hosted workflow. This file has no active workflow at CP107.
    read=github_request(env['GH_TOKEN'])
    a,seed,jobs=prepare(env,read,stage)
    if precheck:return {'status':'ADMISSION_PASS_NO_ROLE_CREDENTIAL'}
    if stage=='admit':
        return {'scope_sha':h.scope_digest(a['scope']),'approval_sha':a['evidence']['approval_sha']}
    bound=[]
    def provider(role):
        d.start("ROLE_BINDING","SQL_BINDING")
        if role=='runtime_signer':
            d.mark('SIGNER')
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            raw=bytes.fromhex(env['CPS_TECH_SIGNER_HEX']);require(len(raw)==32,'signer shape')
            sk=Ed25519PrivateKey.from_private_bytes(raw)
            require(sk.public_key().public_bytes_raw().hex()==a['signer_public'],'signer identity')
            return sk.sign
        if role=='git_publisher':
            d.mark('ANCHOR')
            return ReceiptAnchorCandidate(github_request(env['GH_TOKEN'],writer=True),a['signer_public'],technical=True)
        d.mark("DRIVER")
        import psycopg
        require(psycopg.pq.__impl__=='binary','locked binary driver')
        d.mark('SQL_BINDING')
        b=seed['bindings'][role];require(set(b)=={'host','login','database'},'SQL binding')
        d.mark('SQL_SECRET_JSON')
        port=bind_tls_candidate(Binding(role,b['login'],b['database']),b['host'],
            json.loads(env['CPS_TECH_SQL_JSON']),Path(env['CPS_TECH_ASSEMBLY']).resolve()/CA_PATH,seed['ca_pin'],
            connect=psycopg.connect,environment=env,observe=d.mark)
        bound.append(port)
        if stage=='claim':
            d.start('WRONG_SCOPE_NEGATIVE','PROTOCOL_BEFORE_SQL')
            args=_evidence_values(a['scope'],a['evidence']);bad=(args[0],'9'*64 if args[1]!='9'*64 else '8'*64,*args[2:])
            _expect_sql_denied(lambda:port(role,CLAIM,bad),'P0001','analytical claim rejected',diagnostic=d)
        if stage=='result_write':
            d.start('CAP_NEGATIVE','PROTOCOL_BEFORE_SQL')
            r,_,_,_=h.documents(a);args=(a['scope']['authorization_id'],h.scope_digest(a['scope']),'RESULT',
                r['result_sha256'],None,b'{}',b'x'*(h.TECH_CAP+1),None)
            _expect_sql_denied(lambda:port(role,PUBLISH,args),'P0001','analytical output cap exceeded',diagnostic=d)
        d.start('PRIMARY','PROTOCOL_BEFORE_SQL')
        return port
    d.start('NEEDS','NEEDS')
    needs=_needs(env,stage)
    d.start('PRIMARY','PROTOCOL_BEFORE_SQL')
    out=h.stage_dispatch(a,stage,needs,jobs,provider)
    if stage in ('claim','result_write','complete','answer_write'):
        d.start('DUPLICATE_NEGATIVE','PROTOCOL_BEFORE_SQL')
    # Deliberate, bounded negative attempts only in artificial validation;
    # no retry on a failure, never a formal claim or output.
    if stage=='claim':_expect_sql_denied(lambda:h.claim_stage(a,bound[0]),'23505',diagnostic=d)
    if stage=='result_write':_expect_sql_denied(lambda:h.publish_result(a,needs['claim_read'],bound[0]),'23505',diagnostic=d)
    if stage=='complete':_expect_sql_denied(lambda:h.complete_result(a,h._unpack_terminal(needs['sign']),bound[0]),'P0001','analytical completion rejected',diagnostic=d)
    if stage=='answer_write':_expect_sql_denied(lambda:h.submit_answers(a,h._unpack_terminal(needs['sign']),needs['terminal_read'],
          needs['review_verify'],needs['delivery']['packet_sha256'],bound[0]),'23505',diagnostic=d)
    return out

def main(diagnostic=None):
    d=diagnostic or Diagnostic(os.environ.get("GITHUB_JOB"))
    # The reviewed workflow runs a precheck step without role secret, then
    # repeats admission in the role step. No CLI dispatch inputs/override.
    require(len(sys.argv)==2 and sys.argv[1] in ('precheck','stage'),'hosted command')
    stage=os.environ['GITHUB_JOB']
    result=execute(os.environ,stage,precheck=sys.argv[1]=='precheck',diagnostic=d)
    if sys.argv[1]=='stage':
        d.start('OUTPUT','OUTPUT')
        raw=canonical(result).decode().strip()
        require(len(raw)<=32768 and '\n' not in raw,'metadata output')
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as f:f.write('payload='+raw+'\n')
    print('ARTIFICIAL TECHNICAL STAGE PASS: '+stage)

if __name__=='__main__':
    d=Diagnostic(os.environ.get('GITHUB_JOB'))
    try:main(d)
    except Exception as exc:
        # Do not print credential-bearing provider exception/tracebacks.
        print(d.failure(exc),file=sys.stderr);sys.exit(1)
