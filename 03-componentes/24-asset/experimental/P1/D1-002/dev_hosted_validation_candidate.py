"""Technical-validation stage contract. No production client/secret lookup.
The technical run uses only deterministic artificial protocol documents, no S3
or detector/reviewer. All connected actions require a separate owner approval.
"""
from dev_runtime_candidate import (
    check_scope, scope_digest, pin_nonzero, canonical, sha, require, EXPERIMENT,
)
from dev_analytical_candidate import decode
from dev_formal_ports_candidate import claim_pin, ControlPortCandidate
from dev_formal_flow_candidate import receipt_body, verify_signed_receipt, _control_complete
from dev_relational_output_candidate import OutputSqlPort
from review_sampler import answer_template
from review_package import read_answers
from human_review import sha256_obj

REPO='rogerio-raposo/CRYPTO-PRO-SUITE'
ACTOR='rogerio-raposo'
WORKFLOW='.github/workflows/asset-analytical-technical-validation.yml'
TECH_CAP=1048576
FIXTURE_MANIFEST=sha(b'ASSET-P1-D1-002|ARTIFICIAL-TECHNICAL-ONLY|V1')
FIXTURE_ADJUDICATION=sha(b'NO-SCIENTIFIC-ADJUDICATION|ARTIFICIAL-TECHNICAL-ONLY|V1')
FIXTURE_INPUT=sha(b'NO-SOURCE-BYTES|ARTIFICIAL-TECHNICAL-ONLY|V1')
LIVE_ENABLED=False

def admit(raw,pin,scope,identity,run,now,control_seed,output_seed):
    """Independent canonical owner record, measured identity, real API facts
    and admin-provisioned seed metadata. Test records cannot grant access.
    No call, seed, or credentials here.
    """
    s=check_scope(scope)
    require(s['mode']=='SYNTHETIC_ONLY' and s['dataset_manifest']==FIXTURE_MANIFEST
            and s['adjudication']==FIXTURE_ADJUDICATION,'technical artificial-only scope')
    keys={'runner_sha','code_sha','config_sha','dependencies_sha'}
    require(type(identity) is dict and set(identity)==keys and all(s[k]==identity[k] for k in keys),'measured identity')
    d=decode(raw,pin)
    require(set(d)=={'kind','decision','scope','issued_at','expires_at','decision_reference','cap','signer_public','anchor_head'}
            and d['kind']=='OWNER_TECHNICAL_VALIDATION_RECORDED' and d['decision']=='ONE_ARTIFICIAL_CONNECTED_VALIDATION'
            and d['scope']==s and type(d['decision_reference']) is str and bool(d['decision_reference'].strip())
            and type(now) is type(d['issued_at']) is type(d['expires_at']) is int
            and d['issued_at']<=now<d['expires_at'] and 0<d['expires_at']-d['issued_at']<=86400
            and type(d['cap']) is int and d['cap']==TECH_CAP and pin_nonzero(d['signer_public'])
            and pin_nonzero(d['anchor_head'],40),'technical owner record')
    require(type(run) is dict and run.get('event')=='workflow_dispatch' and run.get('path')==WORKFLOW
            and run.get('status')=='in_progress' and type(run.get('id')) is int and 0<run['id']<2**63
            and type(run.get('run_attempt')) is int and run['run_attempt']==1 and run.get('head_sha')==s['runner_sha']
            and run.get('repository',{}).get('full_name')==REPO and run.get('head_repository',{}).get('full_name')==REPO
            and run.get('actor',{}).get('login')==ACTOR and run.get('triggering_actor',{}).get('login')==ACTOR,'run identity')
    common={'authorization_id':s['authorization_id'],'scope_sha':scope_digest(s)}
    require(control_seed==common|{'approval_sha':pin,'freeze_sha':None,'runner_sha':s['runner_sha'],
                                  'purpose':s['purpose'],'status':'AUTHORIZED_UNCLAIMED'}
            and output_seed==common|{'purpose':s['purpose'],'active':True,'max_total_bytes':TECH_CAP},
            'technical seed metadata')
    e=common|{'approval_sha':pin,'run_id':run['id'],'attempt':1}
    return {'scope':dict(s),'evidence':e,'claim_head':claim_pin(s,e),'cap':TECH_CAP,
            'signer_public':d['signer_public'],'anchor_head':d['anchor_head'],'live_enabled':False}

def _scope(a):
    s=check_scope(a['scope'])
    require(s['mode']=='SYNTHETIC_ONLY' and s['dataset_manifest']==FIXTURE_MANIFEST
            and s['adjudication']==FIXTURE_ADJUDICATION and a['cap']==TECH_CAP
            and a['live_enabled'] is False and a['claim_head']==claim_pin(s,a['evidence']),
            'technical stage scope')
    return s

def claim_stage(a,call):
    _scope(a)
    return ControlPortCandidate(a,call).claim()

def check_claim(a,state):
    _scope(a)
    require(state==a['evidence']|{'claim_head':a['claim_head'],'status':'CLAIMED','package_sha256':None},
            'technical claim state')
    return state

def documents(a):
    """Pure transport fixture; not detector output or actual human answers."""
    s=_scope(a);base={'experiment':EXPERIMENT,'mode':'SYNTHETIC_ONLY','phase':'DEV'}
    marker='ARTIFICIAL-TRANSPORT-ONLY-NO-SCIENTIFIC-RESULT'
    r=base|{'identity':'FIXTURE-TECHNICAL-'+s['authorization_id'],'manifest_sha256':FIXTURE_MANIFEST,
            'technical_marker':marker,'candidate_lock':None,'formal_execution_authorized':False,
            'admission':a['evidence']|{'claim_head':a['claim_head'],'input_sha256':FIXTURE_INPUT}}
    r['result_sha256']=sha(canonical(r))
    m={'asset':'ARTIFICIAL','timeframe':'1d','cases':[{'status':'SELECTED'}]}
    m['manifest_sha256']=sha256_obj(m)
    p=base|{'manifests':[m],'panels':[{'alias':'TEST-A','technical_marker':marker}],
            'no_selected_profiles':False,'answer_template':answer_template([m])}
    b=base|{'identity':r['identity'],'manifest_sha256':FIXTURE_MANIFEST,'result_sha256':r['result_sha256'],
            'packet_sha256':sha(canonical(p)),'records':[{'profile_id':'PRIVATE-TECHNICAL-TEST-ID'}],
            'status':'PENDING_HUMAN_REVIEW','technical_marker':marker}
    b['binding_sha256']=sha(canonical(b))
    csv=p['answer_template'].splitlines()[0]+'\nARTIFICIAL-1d-C01;YES;NO;NO;YES;INDETERMINATE;YES;NO;ARTIFICIAL TEST ONLY\n'
    ans=base|{'identity':r['identity'],'binding_sha256':b['binding_sha256'],'packet_sha256':b['packet_sha256'],
              'raw_csv':csv,'answers':read_answers(csv,[m]),'status':'REVIEW_CAPTURED_PENDING_ADJUDICATION',
              'candidate_lock':None,'formal_execution_authorized':False,'technical_marker':marker}
    ans['receipt_sha256']=sha(canonical(ans))
    return r,b,p,ans

def publish_result(a,state,call):
    s=_scope(a);check_claim(a,state);r,_,_,_=documents(a);h=r['result_sha256']
    pin=OutputSqlPort(call).publish(s,'RESULT',h,{'result.json':r},a['cap'])
    return {'evidence':a['evidence'],'claim_head':a['claim_head'],'result_sha256':h,
            'package_sha256':pin,'input_sha256':FIXTURE_INPUT}

def verify_result(a,d,state,call):
    s=_scope(a);check_claim(a,state);r,_,_,_=documents(a)
    require(d['evidence']==a['evidence'] and d['claim_head']==a['claim_head']
            and d['input_sha256']==FIXTURE_INPUT and d['result_sha256']==r['result_sha256'],'technical dispatch')
    v,docs=OutputSqlPort(call).verify_documents(s,'RESULT',d['result_sha256'],d['package_sha256'],a['cap'])
    require(docs=={'result.json':r},'exact artificial fixture')
    return {'verified':v,'body':receipt_body(s,d,v)}

def sign_result(a,d,proof,signer):
    s=_scope(a)
    require(d['evidence']==a['evidence'] and d['claim_head']==a['claim_head']
            and d['input_sha256']==FIXTURE_INPUT and proof['body']==receipt_body(s,d,proof['verified']),'verified proof')
    sig=signer(canonical(proof['body']))
    require(type(sig) is bytes and len(sig)==64,'signature')
    raw=canonical({'body':proof['body'],'signature':sig.hex()});pin=sha(raw)
    verify_signed_receipt(raw,pin,proof['body'],a['signer_public'])
    return {'dispatch':d,'verified':proof['verified'],'raw':raw,'pin':pin}

def _terminal(a,t,state=None):
    s=_scope(a);d=t['dispatch'];v=t['verified']
    require(d['evidence']==a['evidence'] and d['claim_head']==a['claim_head']
            and d['input_sha256']==FIXTURE_INPUT,'technical terminal identity')
    verify_signed_receipt(t['raw'],t['pin'],receipt_body(s,d,v),a['signer_public'])
    if state is not None:_control_complete(s,d,state)
    return s,d,v

def complete_result(a,t,call):
    _,d,v=_terminal(a,t)
    return ControlPortCandidate(a,call).complete(v,d)

def publish_receipt(a,t,state,anchor):
    _terminal(a,t,state)
    require(anchor.technical is True and anchor.head()==a['anchor_head'],'technical anchor predecessor')
    new=anchor.append(a['anchor_head'],t['raw'],t['pin'])
    require(anchor.read(new,t['pin'])==t['raw'] and anchor.head()==new,'receipt readback')
    return new

def publish_review(a,t,state,call):
    s,d,v=_terminal(a,t,state);_,b,p,_=documents(a)
    return OutputSqlPort(call).publish(s,'REVIEW',d['result_sha256'],{'binding.json':b,'packet.json':p},a['cap'],prior=v)

def verify_review(a,t,state,pin,call):
    s,d,v=_terminal(a,t,state);_,b,p,_=documents(a)
    w,docs=OutputSqlPort(call).verify_documents(s,'REVIEW',d['result_sha256'],pin,a['cap'],prior=v)
    require(docs=={'binding.json':b,'packet.json':p},'review fixture')
    return w

def deliver(a,w,call):
    s=_scope(a);_,_,p,_=documents(a)
    delivered=OutputSqlPort(call).delivery(s,w,a['cap'])
    require(delivered==p,'blinded delivery fixture')
    return sha(canonical(delivered))

def submit_answers(a,t,state,w,delivered_pin,call):
    s,d,_=_terminal(a,t,state);_,_,p,ans=documents(a)
    require(delivered_pin==sha(canonical(p)),'delivered packet')
    return OutputSqlPort(call).publish(s,'ANSWERS',d['result_sha256'],{'answers.json':ans},a['cap'],prior=w,review_packet=p)

def verify_answers(a,t,state,w,pin,call):
    s,d,_=_terminal(a,t,state);_,_,p,ans=documents(a)
    v,docs=OutputSqlPort(call).verify_documents(s,'ANSWERS',d['result_sha256'],pin,a['cap'],prior=w,review_packet=p)
    require(docs=={'answers.json':ans},'answer fixture')
    return v

def live_entry(*args,**kwargs):
    raise RuntimeError('HOSTED_VALIDATION_DISABLED_PENDING_SEPARATE_OWNER_AUTHORIZATION')

# Fixed logical DAG; actual job credentials are bound only after independently
# measured admitted run and job identities. No admin credentials in this DAG.
JOBS={
 'admit':((),None),
 'claim':(('admit',),'analytic_claim'),
 'claim_read':(('admit','claim'),'analytic_verify'),
 'result_write':(('admit','claim_read'),'output_publish'),
 'result_verify':(('admit','claim_read','result_write'),'output_verify'),
 'sign':(('admit','result_write','result_verify'),'runtime_signer'),
 'complete':(('admit','sign'),'analytic_finalize'),
 'terminal_read':(('admit','sign','complete'),'analytic_verify'),
 'receipt_publish':(('admit','sign','terminal_read'),'git_publisher'),
 'review_write':(('admit','sign','terminal_read','receipt_publish'),'output_publish'),
 'review_verify':(('admit','sign','terminal_read','review_write'),'output_verify'),
 'delivery':(('admit','review_verify'),'output_delivery'),
 'answer_write':(('admit','sign','terminal_read','review_verify','delivery'),'output_answer'),
 'answer_verify':(('admit','sign','terminal_read','review_verify','answer_write'),'output_verify'),
}

def check_jobs(a,stage,api_jobs):
    """Checks GitHub-origin job metadata, not a caller-provided needs boolean.
    Future actual GET must be for the admitted run/attempt, not arbitrary run.
    """
    _scope(a)
    require(stage in JOBS and type(api_jobs) is dict and set(api_jobs)=={'total_count','jobs'}
            and type(api_jobs['jobs']) is list and api_jobs['total_count']==len(api_jobs['jobs'])<=len(JOBS),
            'job inventory')
    jobs={}
    ids=set()
    for j in api_jobs['jobs']:
        n=j.get('name')
        require(n in JOBS and n not in jobs and type(j.get('id')) is int and j['id']>0 and j['id'] not in ids
                and j.get('run_id')==a['evidence']['run_id'] and j.get('run_attempt')==1
                and j.get('head_sha')==a['scope']['runner_sha'],'job identity')
        ids.add(j['id']);jobs[n]=j
    require(stage in jobs and jobs[stage].get('status')=='in_progress' and jobs[stage].get('conclusion') is None,
            'active job identity')
    for need in JOBS[stage][0]:
        require(need in jobs and jobs[need].get('status')=='completed' and jobs[need].get('conclusion')=='success',
                'job predecessor')
    return JOBS[stage][1]

def bind_role(a,stage,api_jobs,provider):
    """One role per job, request the credential only after job checks.
    Provider is future runner-bound, not supplied by dispatch.
    """
    role=check_jobs(a,stage,api_jobs)
    require(role is not None,'no credential for admission')
    return provider(role)

def _unpack_terminal(t):
    require(type(t) is dict and set(t)=={'dispatch','verified','raw_hex','pin'}
            and type(t['raw_hex']) is str and len(t['raw_hex'])<=32768,'terminal wire shape')
    return {k:v for k,v in t.items() if k!='raw_hex'}|{'raw':bytes.fromhex(t['raw_hex'])}

def stage_dispatch(a,stage,needs,api_jobs,provider):
    """Executable stage composition with injected host bindings.
    Metadata-only needs outputs; never serialize credentials/private docs.
    A future approved wrapper must measure and admit every job before calling.
    """
    from dev_formal_flow_candidate import ControlStateReader
    require(stage!='admit' and stage in JOBS and type(needs) is dict and set(needs)==set(JOBS[stage][0]),
            'needs output roster')
    require(needs['admit']=={'scope_sha':scope_digest(_scope(a)),'approval_sha':a['evidence']['approval_sha']},
            'admission output binding')
    port=bind_role(a,stage,api_jobs,provider)
    if stage=='claim':return {'claim_head':claim_stage(a,port)}
    if stage=='claim_read':
        require(needs['claim']=={'claim_head':a['claim_head']},'claim predecessor')
        return check_claim(a,ControlStateReader(port,a['scope']['authorization_id'])())
    if stage=='result_write':return publish_result(a,needs['claim_read'],port)
    if stage=='result_verify':return verify_result(a,needs['result_write'],needs['claim_read'],port)
    if stage=='sign':
        t=sign_result(a,needs['result_write'],needs['result_verify'],port)
        return {k:v for k,v in t.items() if k!='raw'}|{'raw_hex':t['raw'].hex()}
    if stage=='complete':return {'package_sha256':complete_result(a,_unpack_terminal(needs['sign']),port)}
    if stage=='terminal_read':
        t=_unpack_terminal(needs['sign'])
        require(needs['complete']=={'package_sha256':t['verified']['package_sha256']},'complete predecessor')
        state=ControlStateReader(port,a['scope']['authorization_id'])()
        _terminal(a,t,state);return state
    if stage=='receipt_publish':
        t=_unpack_terminal(needs['sign'])
        return {'receipt_pin':t['pin'],'commit':publish_receipt(a,t,needs['terminal_read'],port)}
    if stage=='review_write':
        t=_unpack_terminal(needs['sign']);x=needs['receipt_publish']
        require(x.get('receipt_pin')==t['pin'] and pin_nonzero(x.get('commit'),40),'receipt publication predecessor')
        return {'package_sha256':publish_review(a,t,needs['terminal_read'],port)}
    if stage=='review_verify':
        return verify_review(a,_unpack_terminal(needs['sign']),needs['terminal_read'],needs['review_write']['package_sha256'],port)
    if stage=='delivery':return {'packet_sha256':deliver(a,needs['review_verify'],port)}
    if stage=='answer_write':
        return {'package_sha256':submit_answers(a,_unpack_terminal(needs['sign']),needs['terminal_read'],
                    needs['review_verify'],needs['delivery']['packet_sha256'],port)}
    if stage=='answer_verify':
        v=verify_answers(a,_unpack_terminal(needs['sign']),needs['terminal_read'],needs['review_verify'],
                         needs['answer_write']['package_sha256'],port)
        return {'status':'ARTIFICIAL_TECHNICAL_VALIDATION_PROTOCOL_PASS','verified':v,
                'formal_execution_authorized':False,'candidate_lock':None}
    raise RuntimeError('unknown stage')
