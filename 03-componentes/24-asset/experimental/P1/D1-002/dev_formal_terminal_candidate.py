"""Offline staged terminal protocol and immutable receipt publication.
All external interfaces are injected; live entry stays disabled. The actual
runner must obtain evidence through independent authenticated stage sources,
not arbitrary dispatch inputs. No signer key, Git credentials or DB client.
"""
from dev_formal_flow_candidate import (
    receipt_body, verify_signed_receipt, _result_scope, _control_complete,
)
from dev_runtime_candidate import check_scope, scope_digest, pin_nonzero, require, sha, canonical, MANIFEST, DECISION
from dev_formal_ports_candidate import claim_pin
import base64
import hashlib
import json
import re

REPO='rogerio-raposo/CRYPTO-PRO-SUITE'
ANCHOR_BRANCH='experiment/asset-p1-d1-002-analytical-receipts'
MAX_RECEIPT=16384

def _activation(a,d):
    s=check_scope(a['scope']);e=a['evidence']
    require(s['purpose']=='FORMAL_DEV_ANALYSIS' and a['live_enabled'] is False
        and d['evidence']==e and d['claim_head']==a['claim_head']==claim_pin(s,e),
        'formal terminal activation')
    return s

def verify_result_stage(a,d,*,reader,control_reader):
    """Readback in verifier job; result semantics and input context recomputed."""
    s=_activation(a,d);e=d['evidence'];state=control_reader()
    require(state==e|{'claim_head':d['claim_head'],'status':'CLAIMED','package_sha256':None},
            'terminal requires claimed state')
    v,docs=reader.verify_documents('RESULT',d['result_sha256'],d['package_sha256'],state)
    r=docs['result.json'];_result_scope(s,r)
    require(r['result_sha256']==d['result_sha256'] and r['admission']=={
        'scope_sha':scope_digest(s),'approval_sha':e['approval_sha'],'authorization_id':e['authorization_id'],
        'run_id':e['run_id'],'claim_head':d['claim_head'],'input_sha256':d['input_sha256']},'result admission')
    return {'verified':v,'body':receipt_body(s,d,v)}

def sign_stage(a,d,proof,signer):
    """Signer sees only fixed verified metadata, not private output or SQL role."""
    s=_activation(a,d)
    require(set(proof)=={'verified','body'} and proof['body']==receipt_body(s,d,proof['verified']),
            'verified proof binding')
    signature=signer(canonical(proof['body']))
    require(type(signature) is bytes and len(signature)==64,'signature shape')
    raw=canonical({'body':proof['body'],'signature':signature.hex()})
    pin=sha(raw);verify_signed_receipt(raw,pin,proof['body'],a['signer_public'])
    return {'dispatch':d,'verified':proof['verified'],'raw':raw,'pin':pin}

def complete_stage(a,terminal,authority):
    """Separate writer; never complete from a mere package digest."""
    d=terminal['dispatch'];s=_activation(a,d);v=terminal['verified']
    verify_signed_receipt(terminal['raw'],terminal['pin'],receipt_body(s,d,v),a['signer_public'])
    require(authority.complete(v,d)==v['package_sha256'],'Control completion')
    return v['package_sha256']

def publish_stage(a,terminal,*,control_reader,anchor,expected_head):
    """Independent terminal SQL read before a metadata-only non-forced CAS.
    A failure after SQL COMPLETE is reconciliation, never automatic retry.
    """
    d=terminal['dispatch'];s=_activation(a,d);v=terminal['verified']
    verify_signed_receipt(terminal['raw'],terminal['pin'],receipt_body(s,d,v),a['signer_public'])
    _control_complete(s,d,control_reader())
    require(anchor.head()==expected_head and pin_nonzero(expected_head,40),'anchor predecessor')
    new=anchor.append(expected_head,terminal['raw'],terminal['pin'])
    require(pin_nonzero(new,40) and anchor.read(new,terminal['pin'])==terminal['raw']
            and anchor.head()==new,'anchor readback')
    return {'receipt_pin':terminal['pin'],'commit':new,'verified':v}

def _git_blob(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

class ReceiptAnchorCandidate:
    """Fixed GitHub REST route contract with injected authenticated request.
    No HTTP client, token, created ref, retry or arbitrary path. The future
    runner must bind the dedicated branch and publisher permission at Freeze.
    """
    def __init__(self,request,public,*,technical=False):
        require(pin_nonzero(public) and type(technical) is bool,'signer pin')
        self.request,self.public,self.technical=request,public,technical
        self.root='/repos/'+REPO

    def _call(self,method,path,data=None):
        return self.request(method,self.root+path,data)

    def head(self):
        r=self._call('GET','/git/ref/heads/'+ANCHOR_BRANCH)
        require(r.get('ref')=='refs/heads/'+ANCHOR_BRANCH and r['object']['type']=='commit'
                and pin_nonzero(r['object']['sha'],40),'anchor ref')
        return r['object']['sha']

    def _path(self,pin):
        require(pin_nonzero(pin),'receipt pin')
        return 'receipts/asset-dev/'+('technical/' if self.technical else '')+pin+'.json'

    def read(self,commit,pin):
        require(pin_nonzero(commit,40),'commit pin')
        path=self._path(pin)
        r=self._call('GET','/contents/'+path+'?ref='+commit)
        require(r.get('type')=='file' and r.get('path')==path and r.get('encoding')=='base64'
                and type(r.get('size')) is int and 0<r['size']<=MAX_RECEIPT,'receipt object')
        raw=base64.b64decode(''.join(r['content'].splitlines()),validate=True)
        require(len(raw)==r['size'] and sha(raw)==pin and r.get('sha')==_git_blob(raw),'receipt object pin')
        return raw

    def append(self,old,raw,pin):
        require(pin_nonzero(old,40) and self.head()==old and type(raw) is bytes
                and 0<len(raw)<=MAX_RECEIPT and sha(raw)==pin,'CAS scope')
        d=json.loads(raw);body=d['body']
        require(set(body)=={'kind','mode','experiment','phase','scope_sha','authorization_id','approval_sha',
            'github_run_id','attempt','claim_head','dataset_manifest','adjudication','freeze_sha','input_sha256',
            'result_sha256','package_sha256','status','formal_execution_authorized','candidate_lock'}
            and body['kind']=='ASSET_DEV_ANALYTICAL_RESULT_RECEIPT'
            and body['mode']==('SYNTHETIC_ONLY' if self.technical else 'REAL_DEV_ANALYTICAL_CANDIDATE') and body['experiment']=='ASSET-P1-D1-002'
            and body['phase']=='DEV' and body['status']=='COMPLETE_RESULT_ONLY'
            and body['formal_execution_authorized'] is False and body['candidate_lock'] is None
            and type(body['github_run_id']) is int and body['github_run_id']>0 and body['attempt']==1
            and type(body['authorization_id']) is str and re.fullmatch(r'[0-9a-f]{32}',body['authorization_id'])
            and all(pin_nonzero(body[k]) for k in ('scope_sha','approval_sha','claim_head','dataset_manifest',
                'adjudication','input_sha256','result_sha256','package_sha256'))
            and ((self.technical and body['freeze_sha'] is None and body['dataset_manifest']!=MANIFEST and body['adjudication']!=DECISION)
                 or (not self.technical and pin_nonzero(body['freeze_sha']) and body['dataset_manifest']==MANIFEST and body['adjudication']==DECISION)),
            'metadata only')
        verify_signed_receipt(raw,pin,body,self.public)
        parent=self._call('GET','/git/commits/'+old)
        require(parent.get('sha')==old and pin_nonzero(parent['tree']['sha'],40),'anchor parent')
        path=self._path(pin)
        tree=self._call('POST','/git/trees',{'base_tree':parent['tree']['sha'],
            'tree':[{'path':path,'mode':'100644','type':'blob','content':raw.decode()}]})['sha']
        require(pin_nonzero(tree,40) and tree!=parent['tree']['sha'],'new receipt tree')
        new=self._call('POST','/git/commits',{'message':'Asset DEV analytical receipt '+pin,
                                             'tree':tree,'parents':[old]})['sha']
        require(pin_nonzero(new,40) and new!=old,'candidate commit')
        commit=self._call('GET','/git/commits/'+new)
        require(commit.get('sha')==new and commit.get('tree',{}).get('sha')==tree
                and [p['sha'] for p in commit['parents']]==[old],'commit parent/tree')
        diff=self._call('GET','/compare/'+old+'...'+new)
        require(diff.get('status')=='ahead' and diff.get('ahead_by')==1 and diff.get('behind_by')==0
                and len(diff['files'])==1 and diff['files'][0]['filename']==path
                and diff['files'][0]['status']=='added' and diff['files'][0]['sha']==_git_blob(raw),
                'only immutable receipt added')
        require(self.read(new,pin)==raw and self.head()==old,'prepublication readback')
        updated=self._call('PATCH','/git/refs/heads/'+ANCHOR_BRANCH,{'sha':new,'force':False})
        require(updated.get('object',{}).get('sha')==new and self.head()==new,'CAS publication')
        return new

def live_entry(*args,**kwargs):
    raise RuntimeError('FORMAL_HOSTED_ENTRY_DISABLED_PENDING_FREEZE_AND_AUTHORIZATION')
