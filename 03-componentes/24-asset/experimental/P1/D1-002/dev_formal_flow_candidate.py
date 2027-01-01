"""Formal analytical orchestration candidate, offline; no live entry or clients.

The real admission/compute recipe is separated from the synthetic integration.
The latter uses independent injected roles and temporary artificial fixtures.
Neither route can grant formal DEV authority or create a lock.
"""
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from dev_analytical_candidate import (
    DECISION, MANIFEST, RECEIPT, PROVENANCE, ANCHOR, RUN, MAX_GZIP, decode, check_cells,
    verify_real_metadata, rows_from_blob, _validate_cell, require, sha, CandidateError,
)
from dev_runtime_candidate import (
    check_scope, scope_digest, approval, pin_nonzero, real_input_inventory, MAX_OBJECT,
    PREPARED, claim_synthetic,
)
from dev_selection_candidate import _read_fixture, _result, SPEC, SPEC_SHA
from dev_review_candidate import _selection_contents, _selection_evidence, _review_documents
from offline_pipeline import _measure_detectors
from phase_control_d1002 import canonical, digest, scope as windows, EXPERIMENT
from scored_metrics import validate_records
from synthetic_gate import read_spec
from review_package import prepare_panels, _prepare_admitted_panels, read_answers

LIVE_ENABLED=False
WORKFLOW='.github/workflows/asset-dev-analytical-formal.yml'
REPO='rogerio-raposo/CRYPTO-PRO-SUITE'
ACTOR='rogerio-raposo'


def authorize_formal_plan(s, owner_record, owner_pin, now, api_run, *, identity, freeze, freeze_pin,
                          decision, receipt, provenance):
    """Pure admission recipe, not permission to connect. No real record issued.

    Actual identity, independently pinned Freeze/owner bytes, and actual GitHub
    response must be obtained by future separately authorized hosted binding.
    """
    check_scope(s)
    require(s['mode']=='REAL_DEV_ANALYTICAL_CANDIDATE' and s['purpose']=='FORMAL_DEV_ANALYSIS'
            and s['freeze_sha']==freeze_pin,'formal scope')
    fields={'runner_sha','code_sha','config_sha','dependencies_sha'}
    require(type(identity) is dict and set(identity)==fields and all(s[k]==identity[k] for k in fields),
            'measured identity mismatch')
    f=decode(freeze,freeze_pin)
    require(set(f)=={'kind','decision','experiment','phase','identity','dataset_manifest','adjudication',
                    'output_backend','max_total_bytes','runtime_signer_public','decision_reference'}
            and f['kind']=='ASSET_DEV_EXECUTION_FREEZE' and f['decision']=='APPROVED'
            and f['experiment']==EXPERIMENT and f['phase']=='DEV' and f['identity']==identity
            and f['dataset_manifest']==MANIFEST and f['adjudication']==DECISION
            and f['output_backend']=='PRIVATE_DEV_POSTGRESQL'
            and type(f['max_total_bytes']) is int and 0<f['max_total_bytes']<=MAX_OBJECT
            and pin_nonzero(f['runtime_signer_public'])
            and type(f['decision_reference']) is str and bool(f['decision_reference'].strip()),'Freeze contract')
    r=api_run
    require(type(r) is dict and r.get('event')=='workflow_dispatch' and r.get('path')==WORKFLOW
            and r.get('status')=='in_progress' and type(r.get('run_attempt')) is int and r['run_attempt']==1
            and type(r.get('id')) is int and r['id']>0 and r.get('head_sha')==s['runner_sha']
            and r.get('repository',{}).get('full_name')==REPO and r.get('head_repository',{}).get('full_name')==REPO
            and r.get('actor',{}).get('login')==ACTOR and r.get('triggering_actor',{}).get('login')==ACTOR,
            'formal run identity')
    ev=approval(owner_record,owner_pin,s,now,{'id':r['id'],'attempt':1,'head_sha':s['runner_sha'],
                      'event':'workflow_dispatch','repository':REPO,'actor':ACTOR})
    decode(receipt,RECEIPT);decode(provenance,PROVENANCE)
    by,gm,allowed=real_input_inventory(decision)
    require(len(by)==32 and len(allowed)==64 and sum(allowed.values())==3082322
            and all(n<=MAX_GZIP for n in allowed.values()),'CP90 roster')
    return {'evidence':ev,'max_total_bytes':f['max_total_bytes'],'signer_public':f['runtime_signer_public'],
            'input_objects':64,'input_stored_bytes':3082322,'manifest_sha256':MANIFEST,'adjudication':DECISION,
            'formal_execution_enabled':False}


def _real_cells_from_supplied_bytes(s, decision, manifest, receipt, provenance, blobs):
    """Pure private recipe for already-supplied bytes, deliberately disabled.

    A future formal entry must bind authenticated claim first, then obtain
    exactly the bounded CP99 input bytes in an approved runner. No S3/client here.
    """
    require(LIVE_ENABLED,'formal input disabled')
    return _admitted_cells_recipe(s,decision,manifest,receipt,provenance,blobs)


def _admitted_cells_recipe(s,decision,manifest,receipt,provenance,blobs):
    """Pure recipe: caller must authenticate durable claim before supplying bytes."""
    check_scope(s)
    require(s['mode']=='REAL_DEV_ANALYTICAL_CANDIDATE' and s['purpose']=='FORMAL_DEV_ANALYSIS',
            'formal input scope')
    verify_real_metadata(decision,manifest,receipt,provenance,anchor=ANCHOR)
    by,gm,allowed=real_input_inventory(decision)
    require(type(blobs) is dict and set(blobs)==set(allowed),'exact complete CP90 input set')
    cells={}
    for k,c in sorted(by.items()):
        a,b=(rows_from_blob(blobs[PREPARED+c[n]['path']],c[n]) for n in ('audit','analytical'))
        islands=_validate_cell(c,gm[k[0],k[2]],a,b,instrument=c['asset'],venue='Binance Spot')
        cells[k]={'rows':b,'sha256':digest(b),'islands':len(islands),'coverage':c['coverage']}
    return cells


def _verify_admitted_real_cells(s,cells,decision):
    """Reconcile the immutable CP90 analytical byte pin before any real replay."""
    by,_,_=real_input_inventory(decision)
    require(set(cells)==set(by)==set(windows('DEV')),'complete admitted real scope')
    for k,c in sorted(by.items()):
        x=cells[k];rows=x['rows'];w=windows('DEV')[k]
        require(x['coverage']==c['coverage'] and len(rows)==c['analytical']['rows'] and
                sha(b''.join(canonical(r) for r in rows))==c['analytical']['canonical_sha256'] and
                digest(rows)==x['sha256'] and all(r.get('instrument')==k[0] and
                r.get('venue')=='Binance Spot' for r in rows) and
                len(validate_records(rows,w))==x['islands'] and
                sum(r['open_time_us']>=w.start_us for r in rows)==c['coverage']['score_kept'],
                'admitted real cell pin/exposure')


def _real_selection_candidate(s, cells, claim_evidence,claim_head,decision):
    require(LIVE_ENABLED,'formal selection disabled')
    return _selection_recipe(s,cells,claim_evidence,claim_head,decision)


def _selection_recipe(s,cells,claim_evidence,claim_head,decision):
    check_scope(s);require(s['purpose']=='FORMAL_DEV_ANALYSIS' and s['mode']=='REAL_DEV_ANALYTICAL_CANDIDATE',
                          'formal scope')
    _claim_binding(s,claim_evidence,claim_head)
    _verify_admitted_real_cells(s,cells,decision)
    def measurement(spec,tf,method,data):
        def validate(c,source):
            k=(c[0],tf,c[1]);w=windows('DEV')[k];rows=source['rows']
            require(digest(rows)==source['sha256'] and all(x.get('instrument')==k[0] and
                    x.get('venue')=='Binance Spot' for x in rows),'admitted real identity')
            require(len(validate_records(rows,w))==source['islands'] and
                    sum(x['open_time_us']>=w.start_us for x in rows)==source['coverage']['score_kept'],
                    'admitted exposure')
            return w
        return _measure_detectors(spec,tf,method,data,validate)
    return _result(read_spec(SPEC),cells,s['authorization_id'],MANIFEST,mode=s['mode'],
                   detector_measure=measurement,context=_input_context(s,claim_evidence,claim_head,cells))


def _real_review_candidate(s,cells,result,receipt,control_state,decision):
    require(LIVE_ENABLED,'formal review disabled')
    return _review_recipe(s,cells,result,receipt,control_state,decision)


def _review_recipe(s,cells,result,receipt,control_state,decision):
    check_scope(s);require(s['purpose']=='FORMAL_DEV_ANALYSIS' and s['mode']=='REAL_DEV_ANALYTICAL_CANDIDATE',
                          'formal review scope')
    _verify_admitted_real_cells(s,cells,decision)
    _review_chain(s,result,receipt,control_state,cells)
    ids,ev,h=_selection_contents(result,result['result_sha256'])
    def render(m,j,rows,w,runs,aliases):
        return _prepare_admitted_panels(m,j,rows,w,runs,aliases,instrument=m['asset'])
    return _review_documents(cells,ids,ev,h,s['authorization_id'],MANIFEST,mode=s['mode'],renderer=render)


def _claim_binding(s,e,head):
    require(type(e) is dict and set(e)=={'scope_sha','approval_sha','authorization_id','run_id','attempt'}
            and e['scope_sha']==scope_digest(s) and e['authorization_id']==s['authorization_id']
            and pin_nonzero(e['approval_sha']) and type(e['run_id']) is int and e['run_id']>0
            and type(e['attempt']) is int and e['attempt']==1 and pin_nonzero(head),'claim identity')


def _input_context(s,e,head,cells):
    _claim_binding(s,e,head)
    require(set(cells)==set(windows('DEV')),'complete cell set')
    roster=[{'cell':list(k),'rows_sha256':v['sha256'],'islands':v['islands'],'coverage':v['coverage']}
            for k,v in sorted(cells.items())]
    return {'scope_sha':scope_digest(s),'approval_sha':e['approval_sha'],'authorization_id':e['authorization_id'],
            'run_id':e['run_id'],'claim_head':head,'input_sha256':sha(canonical(roster))}


class _ClaimProof:
    """No second state mutation; fixture loader checks pre-consumed Control claim."""
    def __init__(self,identity,pin):self.identity,self.pin,self.used=identity,pin,False
    def claim(self,identity,pin):
        require(not self.used and identity==self.identity and pin==self.pin,'fixture claim binding')
        self.used=True


def execute_synthetic_candidate(s,owner_record,owner_pin,now,run,*,manifest,identity,read_blob,
                                authority,writer,cap):
    """Actual offline composition: claim -> all bytes -> frozen selection -> private insert."""
    check_scope(s);require(s['mode']=='SYNTHETIC_ONLY','synthetic only')
    pin=s['dataset_manifest']
    # Metadata shape before claim; all byte reads strictly after durable claim.
    m=decode(manifest,pin)
    require(m.get('mode')=='SYNTHETIC_ONLY' and m.get('identity')==identity
            and m.get('phase')=='DEV' and m.get('formal_execution_authorized') is False
            and m.get('experiment')==EXPERIMENT and type(identity) is str and identity.startswith('FIXTURE-'),'fixture scope')
    by,_=check_cells(m['cells'],m['gap_lists'])
    require(all(c['dataset_version']==f'FIXTURE-{c["asset"]}-{c["segment"]}' for c in by.values()),'fixture versions')
    e,head=claim_synthetic(s,owner_record,owner_pin,now,run,authority)
    cells=_read_fixture(manifest,pin,identity,_ClaimProof(identity,pin),read_blob)
    context=_input_context(s,e,head,cells)
    result=_result(read_spec(SPEC),cells,identity,pin,mode='SYNTHETIC_ONLY',context=context)
    package=writer.publish(s,'RESULT',result['result_sha256'],{'result.json':result},cap)
    # No output body in job metadata. Pin result, claim and admitted roster.
    return {'evidence':e,'claim_head':head,'result_sha256':result['result_sha256'],
            'package_sha256':package,'input_sha256':context['input_sha256']}


def receipt_body(s,dispatch,verified):
    e=dispatch['evidence'];head=dispatch['claim_head'];_claim_binding(s,e,head)
    require(verified=={'stage':'RESULT','scope_sha':scope_digest(s),'result_sha256':dispatch['result_sha256'],
                       'package_sha256':dispatch['package_sha256']} and
            pin_nonzero(dispatch['input_sha256']),'verified receipt binding')
    return {'kind':'ASSET_DEV_ANALYTICAL_RESULT_RECEIPT','mode':s['mode'],'experiment':EXPERIMENT,'phase':'DEV',
            'scope_sha':scope_digest(s),'authorization_id':e['authorization_id'],'approval_sha':e['approval_sha'],
            'github_run_id':e['run_id'],'attempt':1,'claim_head':head,'dataset_manifest':s['dataset_manifest'],
            'adjudication':s['adjudication'],'freeze_sha':s['freeze_sha'],'input_sha256':dispatch['input_sha256'],
            'result_sha256':verified['result_sha256'],'package_sha256':verified['package_sha256'],
            'status':'COMPLETE_RESULT_ONLY','formal_execution_authorized':False,'candidate_lock':None}


def verify_signed_receipt(raw,pin,expected,public):
    d=decode(raw,pin)
    require(set(d)=={'body','signature'} and d['body']==expected and pin_nonzero(public)
            and pin_nonzero(d['signature'],128),'receipt identity')
    try:Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(bytes.fromhex(d['signature']),canonical(expected))
    except Exception as exc:raise CandidateError('receipt signature denied') from exc
    return d


def finalize_synthetic_candidate(s,dispatch,*,reader,authority,control_reader,cap,signer,public,anchor,expected_head):
    """Readback independent of writer; terminal SQL then signed metadata CAS."""
    check_scope(s);require(s['mode']=='SYNTHETIC_ONLY','synthetic only')
    e,head=dispatch['evidence'],dispatch['claim_head'];_claim_binding(s,e,head)
    require(pin_nonzero(expected_head,40) and anchor.head()==expected_head,'anchor predecessor')
    verified,docs=reader.verify_documents(s,'RESULT',dispatch['result_sha256'],dispatch['package_sha256'],cap)
    result=docs['result.json'];_result_scope(s,result);ctx=result.get('admission')
    require(ctx=={'scope_sha':scope_digest(s),'approval_sha':e['approval_sha'],'authorization_id':e['authorization_id'],
                  'run_id':e['run_id'],'claim_head':head,'input_sha256':dispatch['input_sha256']},'admission identity')
    body=receipt_body(s,dispatch,verified)
    # Sign and authenticate candidate before changing terminal state; the
    # signature is not published until exact terminal database state is read.
    sig=signer(canonical(body))
    require(type(sig) is bytes and len(sig)==64,'signer output')
    raw=canonical({'body':body,'signature':sig.hex()});pin=sha(raw)
    verify_signed_receipt(raw,pin,body,public)
    require(authority.complete(e,head,verified['package_sha256'])==verified['package_sha256'],'completion')
    _control_complete(s,dispatch,control_reader())
    # Adapter contract: exact old head, non-force, immutable metadata only,
    # no retry. A post-completion publication failure requires reconciliation.
    new=anchor.publish(expected_head,raw,force=False)
    require(pin_nonzero(new,40) and new!=expected_head and anchor.read(new)==raw,'anchor readback')
    return {'pin':pin,'commit':new,'verified':verified}


class ControlStateReader:
    """Fixed metadata-only query; concrete role binding remains unprovisioned."""
    QUERY=("SELECT a.scope_sha,a.approval_sha,a.authorization_id,s.github_run_id,s.attempt,"
           "s.claim_head,s.status,s.result_package_sha FROM cps_asset_analytics.authorization a "
           "JOIN cps_asset_analytics.state s USING(authorization_id) WHERE a.authorization_id=%s")
    def __init__(self,call,authorization_id):
        from dev_runtime_candidate import ident
        require(ident(authorization_id),'control lookup identity')
        self.call,self.id=call,authorization_id
    def __call__(self):
        row=self.call('analytic_verify',self.QUERY,(self.id,))
        require(type(row) is tuple and len(row)==8,'exact Control state row')
        return dict(zip(('scope_sha','approval_sha','authorization_id','run_id','attempt','claim_head',
                         'status','package_sha256'),row))


def _control_complete(s,dispatch,state):
    e=dispatch['evidence']
    require(state=={'scope_sha':scope_digest(s),'approval_sha':e['approval_sha'],
                    'authorization_id':s['authorization_id'],'run_id':e['run_id'],'attempt':1,
                    'claim_head':dispatch['claim_head'],'status':'COMPLETE',
                    'package_sha256':dispatch['package_sha256']},'independent Control state')


def _result_scope(s,result):
    require(result.get('phase')=='DEV' and result.get('mode')==s['mode'] and
            result.get('experiment')==EXPERIMENT and result.get('manifest_sha256')==s['dataset_manifest']
            and result.get('candidate_lock') is None and result.get('formal_execution_authorized') is False
            and result.get('fixture_spec_sha256')==SPEC_SHA and result.get('review_status')=='NOT_AUTHORIZED'
            and result.get('result_sha256')==sha(canonical({k:v for k,v in result.items() if k!='result_sha256'})),
            'result scope')
    if s['mode']=='REAL_DEV_ANALYTICAL_CANDIDATE':
        require(result.get('identity')==s['authorization_id'],'formal result identity')
    _selection_evidence(result)


def _review_chain(s,result,receipt,control,cells):
    # The externally pinned signature and terminal Control state are checked
    # before this exact result/admitted row linkage.
    _result_scope(s,result)
    require(receipt['body']['result_sha256']==result['result_sha256'] and
            receipt['body']['package_sha256']==control['package_sha256'],'result receipt link')
    e={'scope_sha':control['scope_sha'],'approval_sha':control['approval_sha'],'authorization_id':control['authorization_id'],
       'run_id':control['run_id'],'attempt':control['attempt']}
    require(result['admission']==_input_context(s,e,control['claim_head'],cells),'review input drift')


def review_synthetic_candidate(s,dispatch,terminal,*,reader,writer,control_reader,anchor,public,manifest,identity,read_blob,cap):
    check_scope(s);require(s['mode']=='SYNTHETIC_ONLY','synthetic only')
    verified,docs=reader.verify_documents(s,'RESULT',dispatch['result_sha256'],dispatch['package_sha256'],cap)
    require(verified==terminal['verified'],'terminal package pin')
    raw=anchor.read(terminal['commit'])
    r=verify_signed_receipt(raw,terminal['pin'],receipt_body(s,dispatch,verified),public)
    state=control_reader();_control_complete(s,dispatch,state)
    result=docs['result.json'];_result_scope(s,result)
    # No second claim or input read for non-eligible result.
    require(result.get('identity')==identity and result.get('manifest_sha256')==s['dataset_manifest'],'review scope')
    if result['selection']['status']!='DIAGNOSTIC_PROPOSAL':
        return {'status':'NO_REVIEW_ELIGIBLE','result_sha256':dispatch['result_sha256']}
    ids,ev,h=_selection_contents(result,dispatch['result_sha256'])
    cells=_read_fixture(manifest,s['dataset_manifest'],identity,_ClaimProof(identity,s['dataset_manifest']),read_blob)
    _review_chain(s,result,r,state,cells)
    binding,packet=_review_documents(cells,ids,ev,h,identity,s['dataset_manifest'],
                                     mode='SYNTHETIC_ONLY',renderer=prepare_panels)
    p=writer.publish(s,'REVIEW',h,{'binding.json':binding,'packet.json':packet},cap,prior=verified)
    return {'status':binding['status'],'result_sha256':h,'package_sha256':p}


def submit_synthetic_answers(s,identity,verified_review,packet,csv_text,*,writer,cap):
    """Synthetic rehearsal, input responses supplied by test; never infer answers.

    Actual owner authentication and verified review receipt delivery remain
    separately bound by the future private review channel.
    """
    check_scope(s);require(s['mode']=='SYNTHETIC_ONLY' and type(identity) is str
                           and identity.startswith('FIXTURE-'),'synthetic answer scope')
    require(verified_review.get('stage')=='REVIEW' and
            verified_review.get('scope_sha')==scope_digest(s) and
            verified_review.get('review_status')=='PENDING_HUMAN_REVIEW' and
            pin_nonzero(verified_review.get('result_sha256')) and
            pin_nonzero(verified_review.get('binding_sha256')) and
            sha(canonical(packet))==verified_review.get('packet_sha256') and bool(packet.get('panels')),
            'verified review binding')
    answers=read_answers(csv_text,packet['manifests'])
    doc={'experiment':EXPERIMENT,'mode':'SYNTHETIC_ONLY','phase':'DEV','identity':identity,
         'binding_sha256':verified_review['binding_sha256'],'packet_sha256':verified_review['packet_sha256'],
         'raw_csv':csv_text,'answers':answers,'status':'REVIEW_CAPTURED_PENDING_ADJUDICATION',
         'candidate_lock':None,'formal_execution_authorized':False}
    doc['receipt_sha256']=sha(canonical(doc))
    pin=writer.publish(s,'ANSWERS',verified_review['result_sha256'],{'answers.json':doc},cap,
                       prior=verified_review,review_packet=packet)
    return {'status':doc['status'],'package_sha256':pin}


def formal_entry(*args,**kwargs):
    raise CandidateError('FORMAL_DEV_ENTRY_DISABLED_PENDING_FREEZE_AND_AUTHORIZATION')
