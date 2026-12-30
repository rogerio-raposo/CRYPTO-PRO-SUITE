"""CP95 authorized hosted preflight. Only metadata can leave this job."""
import base64
import hashlib
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO='rogerio-raposo/CRYPTO-PRO-SUITE'
BRANCH='experiment/asset-p1-d1-002-real-dev-runner'
WORKFLOW='.github/workflows/asset-dev-analytical-bytes-preflight.yml'
P='03-componentes/24-asset/experimental/P1/D1-002'
OWNER_RECORD='archive/handoffs/asset/authorizations/CP96_DEV_BYTES_PREFLIGHT_AUTHORIZATION.json'
ADJUDICATION='03-componentes/24-asset/experimental/P1/P1_D1_002_DEV_GAP_ADJUDICATION.json'
ANCHOR='ed194aea0ded51f483b994c284b9367969b87b8d'
TERMINAL='real-dev/terminal/5b6da2721ab64fa39a79d9c6b7b0d100/'
BUNDLE='56c64196354d386e9a6e66c8b15d922e04d59ba39b622647eae1326ae2e00158'
IMPLEMENTATION='4cf4626248dcc43fd3ae0d9021284c9df808a41d'
LEGACY='920db7af28d2ec1d1d5791829a7980079525a221'
FEED='10ee2f2e20b01c374968af61f237800ed1c128ae'
API='https://api.github.com/repos/'+REPO
STAGE='START'

def require(x):
    if not x:raise ValueError('admission rejected')

def sha(b):return hashlib.sha256(b).hexdigest()

def command(argv):
    return subprocess.check_output(argv,stderr=subprocess.PIPE,timeout=15).decode().strip()

def git_head(path):
    return command(['git','-C',str(path),'rev-parse','HEAD'])

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def api(route):
    require(route.startswith('/') and not route.startswith('//') and '\n' not in route)
    req=urllib.request.Request(API+route,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],
       'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28',
       'User-Agent':'CPS-DEV-READONLY','Accept-Encoding':'identity'})
    opener=urllib.request.build_opener(NoRedirect,urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    with opener.open(req,timeout=20) as resp:
        require(resp.status==200 and resp.headers.get('Content-Encoding') in (None,'identity'))
        raw=resp.read(2*1024*1024+1)
        require(len(raw)<=2*1024*1024)
        return json.loads(raw)

def get_file(path,ref):
    require(re.fullmatch(r'[0-9a-f]{40}',ref) and re.fullmatch(r'[A-Za-z0-9_./-]+',path))
    d=api('/contents/'+path+'?ref='+ref)
    require(d['type']=='file' and d['path']==path and d['encoding']=='base64')
    b=base64.b64decode(d['content'],validate=False)
    require(len(b)==d['size'] and 0<len(b)<=2*1024*1024)
    return b

def stage_checkout(root,workspace,runner):
    require(git_head(workspace/'runner')==runner and git_head(root)==IMPLEMENTATION and
            git_head(workspace/'legacy_checkout')==LEGACY and
            git_head(workspace/'feed_checkout')==FEED)
    inv_raw=(root/P/'ANALYTICAL_PREFLIGHT_BUNDLE_CANDIDATE.json').read_bytes()
    require(sha(inv_raw)==BUNDLE)
    inv=json.loads(inv_raw)
    for name,prefix,source in [('legacy','03-componentes/24-asset/experimental/P1/code/',workspace/'legacy_checkout'),
                               ('feed','src/experimental/asset_p1_d1_002/',workspace/'feed_checkout')]:
        dest=root/name
        dest.mkdir(exist_ok=True)
        require(dest.is_dir() and not dest.is_symlink())
        for path,pin in inv['files'].items():
            if not path.startswith(name+'/'):continue
            fname=path.split('/')[1]
            require(path==name+'/'+fname and fname.endswith('.py'))
            src=source/prefix/fname
            require(src.is_file() and not src.is_symlink() and sha(src.read_bytes())==pin)
            target=dest/fname
            if target.exists():require(not target.is_symlink() and sha(target.read_bytes())==pin)
            else:shutil.copyfile(src,target)
    return inv_raw

def main():
    global STAGE
    require(len(sys.argv)==2 and sys.argv[1] in ('admit','execute'))
    require(sys.version_info[:2]==(3,12) and sys.platform=='linux')
    workspace=Path(os.environ['GITHUB_WORKSPACE']).resolve()
    require(Path(__file__).resolve().parents[6]==workspace/'runner')
    root=workspace/'suite'
    require(os.environ['GITHUB_REPOSITORY']==REPO and os.environ['GITHUB_REF']=='refs/heads/'+BRANCH and
            os.environ['GITHUB_EVENT_NAME']=='workflow_dispatch' and os.environ['GITHUB_RUN_ATTEMPT']=='1' and
            os.environ['GITHUB_ACTOR']=='rogerio-raposo' and os.environ['GITHUB_TRIGGERING_ACTOR']=='rogerio-raposo')
    runner=os.environ['GITHUB_SHA'];rid=os.environ['GITHUB_RUN_ID']
    require(re.fullmatch(r'[0-9a-f]{40}',runner) and re.fullmatch(r'[1-9][0-9]{0,18}',rid))
    STAGE='SOURCE'
    inv=stage_checkout(root,workspace,runner)
    # No ambient Python path/user site: invoked with -I from isolated venv.
    sys.path[:0]=[str(root/P/'engine'),str(root/'legacy'),str(root/P),str(root/'feed')]
    from dev_runtime_identity import measure
    from dev_preflight_candidate import authorize_preflight
    from dev_analytical_candidate import decode, RECEIPT, PROVENANCE
    from dev_runtime_candidate import real_input_inventory
    from dev_preflight_hosted_candidate import execute_candidate
    identity=measure(inv,BUNDLE,root,runner)
    # Check all imported repository modules resolve to exact source roster.
    files=json.loads(inv)['files']
    for mod in tuple(sys.modules.values()):
        f=getattr(mod,'__file__',None)
        if f:
            path=Path(f).resolve()
            if path.is_relative_to(root) and path!=Path(__file__).resolve():
                require(str(path.relative_to(root)) in files or path.is_relative_to(Path(sys.prefix)))
    STAGE='RUN_IDENTITY'
    run=api('/actions/runs/'+rid)
    require(run['id']==int(rid) and run['head_branch']==BRANCH and type(run['workflow_id']) is int)
    history=api('/actions/workflows/'+str(run['workflow_id'])+'/runs?event=workflow_dispatch&head_sha='+runner+'&per_page=100')
    require(history['total_count']==1 and len(history['workflow_runs'])==1 and history['workflow_runs'][0]['id']==int(rid))
    STAGE='OWNER_RECORD'
    main_ref=api('/branches/main')['commit']['sha']
    raw=get_file(OWNER_RECORD,main_ref)
    owner=json.loads(raw);scope=owner['scope'];pin=sha(raw)
    now=int(time.time())
    auth=authorize_preflight(scope,raw,pin,now,run,actual_identity=identity)
    STAGE='PUBLIC_METADATA'
    decision=get_file(ADJUDICATION,main_ref)
    receipt=get_file(TERMINAL+'receipt.json',ANCHOR)
    provenance=get_file(TERMINAL+'provenance.json',ANCHOR)
    decode(receipt,RECEIPT);decode(provenance,PROVENANCE);real_input_inventory(decision)
    binary=Path(shutil.which('aws') or '/nonexistent').resolve()
    require(binary.is_file() and os.access(binary,os.X_OK))
    tool={'python':sys.version.split()[0],'aws_cli':command([str(binary),'--version']),
          'aws_binary_sha256':sha(binary.read_bytes()),'runner_image':os.environ.get('ImageVersion','unknown'),
          'runner_sha':runner,'approval_sha256':auth['approval_sha'],'bundle_sha256':BUNDLE,
          'owner_record_commit':main_ref}
    print('PREFLIGHT_ADMISSION '+json.dumps(tool,sort_keys=True),flush=True)
    if sys.argv[1]=='admit':return
    STAGE='BOUNDED_RO_GET'
    def credential_reader():
        return json.loads(os.environ['PREFLIGHT_S3_RO_JSON'])
    evidence=execute_candidate(scope=scope,owner_record=raw,owner_record_pin=pin,now=now,
       api_run=run,inventory=inv,inventory_pin=BUNDLE,checkout=root,runner_sha=runner,decision=decision,
       receipt=receipt,provenance=provenance,credential_reader=credential_reader,aws_binary=str(binary))
    # Only cell IDs, hashes, counts, islands and non-price evidence.
    print('PREFLIGHT_EVIDENCE '+json.dumps(evidence,sort_keys=True,separators=(',',':')),flush=True)

if __name__=='__main__':
    try:main()
    except Exception as exc:
        safe={'bounded GET failed','GET range/length','GET digest','manifest complete bounded range','metadata pin mismatch','noncanonical metadata','signature verification','real metadata scope','receipt binding','receipt scope','source identity','manifest cell mismatch','compressed artifact integrity','canonical artifact integrity','noncanonical row/count','invalid bounded artifact','audit scope/completeness','gap flags','invalid complete OHLCV','analytical subset/island mismatch','source byte identity','exact Python source roster','core dependency version','checkout identity','preflight run identity','approval validity/scope','read-only credential shape'}
        label=str(exc) if type(exc).__name__ in ('CandidateError','ValueError') and str(exc) in safe else 'REJECTED'
        print('PREFLIGHT_STOP '+STAGE+' '+label,flush=True)
        sys.exit(1)
