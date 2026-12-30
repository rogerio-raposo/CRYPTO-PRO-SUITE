"""Offline candidate for analytical DEV authority, bounded I/O and private output.

Uses the CP65/CP77 port contracts (PostgreSQL fixed functions, S3 RO ranged GET,
RW conditional PUT). No default clients, credentials, workflow or live entry.
Preparation-only authority/roles are NOT promoted to analytical authorization.
"""
import json
import re
import tempfile
from pathlib import Path
from dataclasses import dataclass

from dev_analytical_candidate import (
    require, sha, decode, check_cells, verify_real_metadata,
    verify_real_cell_bytes, DECISION, MANIFEST, RECEIPT, PROVENANCE, RUN, ANCHOR,
    MAX_GZIP, CandidateError,
)
from phase_control_d1002 import canonical, EXPERIMENT

BUCKET = 'dev-real'
PREPARED = f'd1-002-real-dev/{RUN}/prepared/'
OUTPUT = 'd1-002-analytics/'
MAX_OBJECT = 268435456
LIVE_ENABLED = False
STAGES = {
    'RESULT': ('result.json',),
    'REVIEW': ('binding.json', 'packet.json'),
    'ANSWERS': ('answers.json',),
}


def hexstr(v, n=64):
    return type(v) is str and re.fullmatch(r'[0-9a-f]{%d}' % n, v) is not None


def pin_nonzero(v, n=64):
    return hexstr(v, n) and v != '0'*n


def ident(v):
    return type(v) is str and re.fullmatch(r'[0-9a-f]{32}', v) is not None


def check_scope(s):
    fields = {'experiment','phase','mode','purpose','authorization_id','dataset_manifest',
              'adjudication','runner_sha','code_sha','config_sha','dependencies_sha','freeze_sha'}
    require(type(s) is dict and set(s) == fields and s['experiment'] == EXPERIMENT
            and s['phase'] == 'DEV' and ident(s['authorization_id'])
            and pin_nonzero(s['runner_sha'],40)
            and all(pin_nonzero(s[x]) for x in ('dataset_manifest','adjudication','code_sha',
                                               'config_sha','dependencies_sha')), 'runtime scope')
    if s['mode'] == 'SYNTHETIC_ONLY':
        require(s['purpose']=='SYNTHETIC_ANALYTICAL_REHEARSAL' and s['freeze_sha'] is None,
                'synthetic purpose')
        require(s['dataset_manifest'] != MANIFEST and s['adjudication'] != DECISION,
                'real identity in synthetic path')
    else:
        require(s['mode']=='REAL_DEV_ANALYTICAL_CANDIDATE' and
                s['purpose'] in ('READONLY_BYTES_PREFLIGHT','FORMAL_DEV_ANALYSIS') and
                s['dataset_manifest']==MANIFEST and s['adjudication']==DECISION,
                'real scope')
        require((s['purpose']=='READONLY_BYTES_PREFLIGHT' and s['freeze_sha'] is None) or
                (s['purpose']=='FORMAL_DEV_ANALYSIS' and pin_nonzero(s['freeze_sha'])),
                'execution freeze binding')
    return s


def scope_digest(s):
    return sha(canonical(check_scope(s)))


def approval(raw, expected_pin, expected_scope, now, run):
    """Pure approval contract, not owner authentication.

    expected_pin, scope and run facts must come from independent trusted sources
    in the future runner; a dispatch boolean or self-issued document is invalid.
    Synthetic records use a different kind, mode and purpose.
    """
    s = check_scope(expected_scope)
    d = decode(raw,expected_pin)
    require(set(d)=={'kind','decision','decision_reference','scope','issued_at','expires_at'} and
            d['scope']==s and type(d['decision_reference']) is str and
            0<len(d['decision_reference'].strip())<=256 and
            type(now) is type(d['issued_at']) is type(d['expires_at']) is int and
            d['issued_at']<=now<d['expires_at'] and 0<d['expires_at']-d['issued_at']<=86400,
            'approval validity/scope')
    kind = 'SYNTHETIC_TEST_RECORD' if s['mode']=='SYNTHETIC_ONLY' else 'OWNER_APPROVAL_RECORDED'
    require(d['kind']==kind and d['decision']==s['purpose'], 'approval kind/purpose')
    require(type(run) is dict and set(run)=={'id','attempt','head_sha','event','repository','actor'} and
            type(run['id']) is int and 0<run['id']<10**19 and
            type(run['attempt']) is int and run['attempt']==1 and
            run['head_sha']==s['runner_sha'] and run['event']=='workflow_dispatch' and
            run['repository']=='rogerio-raposo/CRYPTO-PRO-SUITE' and
            run['actor']=='rogerio-raposo','run identity')
    return {'scope_sha':scope_digest(s),'approval_sha':expected_pin,
            'authorization_id':s['authorization_id'],'run_id':run['id'],'attempt':1}


def literal(v):
    if type(v) is int and 0<=v<10**19:
        return str(v)
    require(type(v) is str and re.fullmatch(r'[0-9a-f]{32}|[0-9a-f]{64}',v),'SQL literal')
    return "'"+v+"'"


class SqlAuthority:
    """Fixed function adapter; injected pg only, no direct SQL connection."""
    def __init__(self, pg):
        self.pg=pg

    def claim(self, evidence):
        require(set(evidence)=={'scope_sha','approval_sha','authorization_id','run_id','attempt'}
                and ident(evidence['authorization_id']) and
                pin_nonzero(evidence['scope_sha']) and pin_nonzero(evidence['approval_sha']) and
                type(evidence['run_id']) is int and evidence['run_id']>0 and evidence['attempt']==1,
                'claim evidence')
        vals=[evidence[x] for x in ('authorization_id','scope_sha','approval_sha','run_id','attempt')]
        q='SELECT cps_asset_analytics.claim('+','.join(map(literal,vals))+');'
        h=self.pg('analytic_claim',q).strip()
        require(pin_nonzero(h),'claim receipt')
        return h

    def complete(self, evidence, claim_head, package_sha):
        require(pin_nonzero(claim_head) and pin_nonzero(package_sha), 'completion identity')
        vals=[evidence[x] for x in ('authorization_id','scope_sha','approval_sha','run_id','attempt')]
        q='SELECT cps_asset_analytics.complete('+','.join(map(literal,vals+[claim_head,package_sha]))+');'
        h=self.pg('analytic_finalize',q).strip()
        require(h==package_sha,'terminal receipt')
        return h


class ScopedS3:
    """Exact key allowlists; reuse existing bounded AWS CLI port convention.

    No list, arbitrary key, raw price fetch, unconditional PUT or retry.
    Separate instances/roles for input reading, output writing and verification.
    """
    def __init__(self, aws, mode, allowed):
        require(mode in ('RO','RW') and type(allowed) is dict and allowed, 'storage scope')
        require(all(type(k) is str and re.fullmatch(r'[A-Za-z0-9_./-]{1,256}',k)
                    and '..' not in k.split('/') and type(n) is int and 0<n<=MAX_OBJECT
                    for k,n in allowed.items()), 'storage allowlist')
        self.aws,self.mode,self.allowed=aws,mode,dict(allowed)

    def get(self,key,n,digest):
        require(self.mode=='RO' and key in self.allowed and
                type(n) is int and 0<n<=self.allowed[key] and pin_nonzero(digest),'read scope')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'body'
            resp=json.loads(self.aws('RO',['s3api','get-object','--bucket',BUCKET,
                '--key',key,'--range',f'bytes=0-{n-1}',str(p),'--output','json']))
            require(resp.get('ContentLength')==n and resp.get('ContentRange')==f'bytes 0-{n-1}/{n}'
                    and p.is_file() and not p.is_symlink() and p.stat().st_size==n,'GET range/length')
            b=p.read_bytes()
        require(sha(b)==digest,'GET digest')
        return b

    def put_once(self,key,body):
        require(self.mode=='RW' and key in self.allowed and type(body) is bytes and
                0<len(body)<=self.allowed[key],'write scope')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'body'
            p.write_bytes(body);p.chmod(0o600)
            self.aws('RW',['s3api','put-object','--bucket',BUCKET,'--key',key,
                           '--body',str(p),'--if-none-match','*'])


def real_input_inventory(decision):
    """Pure metadata only: no network, no price body, no detector."""
    d=decode(decision,DECISION)
    by,gm=check_cells(d['cells'],d['gap_lists'])
    require(d['run_id']==RUN and d['manifest_sha256']==MANIFEST and
            d['receipt_sha256']==RECEIPT and d['provenance_sha256']==PROVENANCE and
            d['terminal_anchor_commit']==ANCHOR and d['formal_execution_authorized'] is False,
            'preparation identity')
    return by,gm,{PREPARED+c[n]['path']:c[n]['stored_bytes']
                  for c in by.values() for n in ('audit','analytical')}


def _real_bytes_contract(decision,manifest,receipt,provenance,aws):
    """Inactive adapter contract; invocation requires future separate approval.

    Production entry below is unconditionally disabled. Tests exercise the
    scoped S3 port and validators independently, not a real reader.
    """
    verify_real_metadata(decision,manifest,receipt,provenance,anchor=ANCHOR)
    by,_,allowed=real_input_inventory(decision)
    require(len(allowed)==64 and all(n<=MAX_GZIP for n in allowed.values()), 'prepared inventory')
    ro=ScopedS3(aws,'RO',allowed)
    out=[]
    for k,c in sorted(by.items()):
        blobs=[ro.get(PREPARED+c[n]['path'],c[n]['stored_bytes'],c[n]['stored_sha256'])
               for n in ('audit','analytical')]
        out.append(verify_real_cell_bytes(decision,manifest,receipt,provenance,anchor=ANCHOR,
                   cell_key=k,audit_blob=blobs[0],analytical_blob=blobs[1]))
    return {'status':'BYTES_VERIFIED_NO_ANALYSIS','cells':out,'formal_execution_authorized':False}


def package_prefix(scope,stage):
    s=check_scope(scope)
    require(stage in STAGES and s['purpose']!='READONLY_BYTES_PREFLIGHT','output stage')
    ns='synthetic-only/' if s['mode']=='SYNTHETIC_ONLY' else 'formal-dev/'
    return OUTPUT+ns+s['authorization_id']+'/'+stage.lower()+'/'


def _output_scope(scope,stage,result_sha,documents):
    require(pin_nonzero(result_sha) and type(documents) is dict and
            set(documents)==set(STAGES[stage]),'output document roster')
    if stage=='RESULT':
        d=documents['result.json']
        require(d.get('result_sha256')==result_sha and
                sha(canonical({k:v for k,v in d.items() if k!='result_sha256'}))==result_sha and
                d.get('manifest_sha256')==scope['dataset_manifest'],'result identity')
    elif stage=='REVIEW':
        b,p=documents['binding.json'],documents['packet.json']
        require(b.get('result_sha256')==result_sha and b.get('manifest_sha256')==scope['dataset_manifest']
                and b.get('packet_sha256')==sha(canonical(p)) and
                b.get('binding_sha256')==sha(canonical({k:v for k,v in b.items() if k!='binding_sha256'})),
                'review identity')
    else:
        r=documents['answers.json']
        require(r.get('status')=='REVIEW_CAPTURED_PENDING_ADJUDICATION' and
                pin_nonzero(r.get('binding_sha256')) and pin_nonzero(r.get('packet_sha256')) and
                r.get('receipt_sha256')==sha(canonical({k:v for k,v in r.items() if k!='receipt_sha256'})),
                'answer identity')
    require(all(type(d) is dict and d.get('experiment')==EXPERIMENT and
                d.get('phase')=='DEV' and d.get('mode')==scope['mode']
                for d in documents.values()),'output scope')
    require(all(d.get('candidate_lock') is None and d.get('formal_execution_authorized') is not True
                for d in documents.values()),'no live lock/authorization')


def publish_package(scope,stage,result_sha,documents,aws,*,prior=None):
    """Synthetic-only proof of conditional output writes; no live entry.

    RESULT precedes REVIEW precedes ANSWERS. Independently verified prior
    package receipts are supplied by the verifier, not a user dispatch.
    """
    s=check_scope(scope);require(s['mode']=='SYNTHETIC_ONLY','live output disabled')
    prefix=package_prefix(s,stage)
    _output_scope(s,stage,result_sha,documents)
    if stage=='RESULT':
        require(prior is None,'unexpected predecessor')
    else:
        prev='RESULT' if stage=='REVIEW' else 'REVIEW'
        require(type(prior) is dict and prior.get('stage')==prev and
                prior.get('scope_sha')==scope_digest(s) and prior.get('result_sha256')==result_sha
                and pin_nonzero(prior.get('package_sha256')),'prior verified package')
        if stage=='ANSWERS':
            require(documents['answers.json']['binding_sha256']==prior.get('binding_sha256')
                    and documents['answers.json']['packet_sha256']==prior.get('packet_sha256'),
                    'answers/prior identity')
    bodies={n:canonical(v) for n,v in documents.items()}
    m={'experiment':EXPERIMENT,'phase':'DEV','mode':s['mode'],'stage':stage,
       'scope_sha':scope_digest(s),'result_sha256':result_sha,
       'prior_sha256':None if prior is None else prior['package_sha256'],
       'objects':[{ 'name':n,'bytes':len(b),'sha256':sha(b)} for n,b in sorted(bodies.items())]}
    raw=canonical(m)
    writer=ScopedS3(aws,'RW',{prefix+n:MAX_OBJECT for n in (*STAGES[stage],'manifest.json')})
    require(all(0<len(b)<=MAX_OBJECT for b in [*bodies.values(),raw]),'package bound')
    for n,b in sorted(bodies.items()):
        writer.put_once(prefix+n,b)
    writer.put_once(prefix+'manifest.json',raw)
    return {'manifest':m,'package_sha256':sha(raw),'manifest_bytes':len(raw)}


def verify_package(scope,stage,descriptor,aws,*,prior=None):
    """Independent readback of fixed objects; no claim of production authority."""
    s=check_scope(scope);require(s['mode']=='SYNTHETIC_ONLY','live output disabled')
    prefix=package_prefix(s,stage)
    require(type(descriptor) is dict and set(descriptor)=={'manifest','package_sha256','manifest_bytes'},
            'package descriptor')
    m=descriptor['manifest']
    require(m.get('scope_sha')==scope_digest(s) and m.get('stage')==stage and
            m.get('experiment')==EXPERIMENT and m.get('phase')=='DEV' and m.get('mode')==s['mode']
            and pin_nonzero(m.get('result_sha256')) and
            m.get('prior_sha256')==(None if prior is None else prior.get('package_sha256')),
            'package scope')
    require(stage=='RESULT' and prior is None or stage!='RESULT' and type(prior) is dict and
            prior.get('stage')==('RESULT' if stage=='REVIEW' else 'REVIEW') and
            prior.get('scope_sha')==scope_digest(s) and prior.get('result_sha256')==m['result_sha256'],
            'package sequence')
    objects=m['objects']
    require(type(objects) is list and [x['name'] for x in objects]==sorted(STAGES[stage]) and
            all(set(x)=={'name','bytes','sha256'} for x in objects),'manifest roster')
    reader=ScopedS3(aws,'RO',{prefix+n:MAX_OBJECT for n in (*STAGES[stage],'manifest.json')})
    raw=reader.get(prefix+'manifest.json',descriptor['manifest_bytes'],descriptor['package_sha256'])
    require(raw==canonical(m),'manifest identity')
    docs={}
    for x in objects:
        b=reader.get(prefix+x['name'],x['bytes'],x['sha256'])
        docs[x['name']]=json.loads(b)
        require(canonical(docs[x['name']])==b,'output canonical bytes')
    _output_scope(s,stage,m['result_sha256'],docs)
    out={'stage':stage,'scope_sha':m['scope_sha'],'result_sha256':m['result_sha256'],
         'package_sha256':descriptor['package_sha256']}
    if stage=='REVIEW':
        out.update(binding_sha256=docs['binding.json']['binding_sha256'],
                   packet_sha256=docs['binding.json']['packet_sha256'])
    if stage=='ANSWERS':
        require(docs['answers.json']['binding_sha256']==prior.get('binding_sha256') and
                docs['answers.json']['packet_sha256']==prior.get('packet_sha256'),'answers/prior')
    return out


def claim_synthetic(scope, record, pin, now, run, authority):
    require(check_scope(scope)['mode']=='SYNTHETIC_ONLY','live claim disabled')
    evidence=approval(record,pin,scope,now,run)
    return evidence,authority.claim(evidence)


def finalize_verified_result(scope,evidence,claim_head,descriptor,reader,authority):
    require(check_scope(scope)['mode']=='SYNTHETIC_ONLY' and
            evidence.get('scope_sha')==scope_digest(scope) and
            evidence.get('authorization_id')==scope['authorization_id'],'finalize scope')
    receipt=verify_package(scope,'RESULT',descriptor,reader)
    require(authority.complete(evidence,claim_head,receipt['package_sha256'])==
            receipt['package_sha256'],'completion receipt')
    return receipt


def live_entry(*args,**kwargs):
    raise CandidateError('LIVE_ANALYTICAL_RUNTIME_DISABLED_PENDING_APPROVAL_AND_EXECUTION_FREEZE')
