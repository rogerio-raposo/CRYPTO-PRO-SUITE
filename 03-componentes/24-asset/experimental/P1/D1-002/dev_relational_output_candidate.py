"""Offline-only package transport for the approved DEV PostgreSQL design.

No client factory, credential reader, real entry or SQL connection. Injected
ports are tested with synthetic fixtures. SQL draft is not a PostgreSQL test.
"""
from dataclasses import dataclass
import json
from dev_runtime_candidate import (
    STAGES, MAX_OBJECT, check_scope, scope_digest, pin_nonzero, _output_scope,
    CandidateError, require, sha, canonical, EXPERIMENT,
)

from review_package import read_answers

MAX_MANIFEST=65536
LIVE_ENABLED=False


@dataclass(frozen=True)
class Package:
    stage: str
    pin: str
    manifest: bytes
    doc1: bytes
    doc2: bytes | None


def _scope(s):
    require(check_scope(s)['mode']=='SYNTHETIC_ONLY','formal entry disabled')
    return s


def _previous(s,stage,result,prior):
    if stage=='RESULT':
        require(prior is None,'unexpected predecessor')
        return None
    require(type(prior) is dict and prior.get('stage')==('RESULT' if stage=='REVIEW' else 'REVIEW')
            and prior.get('scope_sha')==scope_digest(s) and prior.get('result_sha256')==result
            and pin_nonzero(prior.get('package_sha256')),'verified predecessor required')
    return prior['package_sha256']


def _bounds(raw, bodies, cap):
    require(type(cap) is int and 0<cap<=MAX_OBJECT and 0<len(raw)<=MAX_MANIFEST
            and all(type(b) is bytes and 0<len(b)<=MAX_OBJECT for b in bodies)
            and len(raw)+sum(map(len,bodies))<=cap,'package exceeds cap')


def _packet_shape(packet):
    require(type(packet) is dict and set(packet)=={'experiment','mode','phase','manifests','panels',
            'no_selected_profiles','answer_template'} and type(packet['panels']) is list
            and len(packet['panels'])<=8 and type(packet['manifests']) is list
            and type(packet['answer_template']) is str,'review packet shape')
    def safe(v):
        if type(v) is dict:
            return not ({'profile_id','method','volatility_ref','buffer','alias_maps','records'}&set(v)) and all(safe(x) for x in v.values())
        if type(v) is list:
            return all(safe(x) for x in v)
        return True
    require(safe(packet),'unblinded review field')


def _review_contract(binding,packet):
    _packet_shape(packet)
    require(binding.get('status')==('PENDING_HUMAN_REVIEW' if packet['panels'] else 'HOLD_NO_ELIGIBLE_CASE'),
            'review delivery eligibility')
    require(type(binding.get('records')) is list and all(type(r.get('profile_id')) is str
            and r['profile_id'].encode() not in canonical(packet) for r in binding['records']),
            'unblinded profile identity')


def _answer_contract(answers,prior,packet):
    require(type(packet) is dict and sha(canonical(packet))==prior.get('packet_sha256')
            and prior.get('review_status')=='PENDING_HUMAN_REVIEW','answer packet identity')
    _packet_shape(packet)
    require(bool(packet['panels']) and type(answers.get('raw_csv')) is str,'answer eligibility')
    require(read_answers(answers['raw_csv'],packet['manifests'])==answers.get('answers'),'CSV/parsed answer mismatch')


def _make_package(scope,stage,result,docs,cap,*,prior=None,review_packet=None):
    s=check_scope(scope)
    require(s["purpose"]!="READONLY_BYTES_PREFLIGHT","output purpose")
    require(stage in STAGES and type(docs) is dict,'stage/roster')
    prior_pin=_previous(s,stage,result,prior)
    _output_scope(s,stage,result,docs)
    if stage=='REVIEW':
        _review_contract(docs['binding.json'],docs['packet.json'])
    if stage=='ANSWERS':
        require(docs['answers.json']['binding_sha256']==prior.get('binding_sha256')
                and docs['answers.json']['packet_sha256']==prior.get('packet_sha256'),'answer binding')
        _answer_contract(docs['answers.json'],prior,review_packet)
    names=STAGES[stage]
    bodies=tuple(canonical(docs[n]) for n in names)
    m={'experiment':EXPERIMENT,'phase':'DEV','mode':s['mode'],'stage':stage,
       'scope_sha':scope_digest(s),'result_sha256':result,'prior_sha256':prior_pin,
       'objects':[{'name':n,'bytes':len(b),'sha256':sha(b)} for n,b in zip(names,bodies)]}
    raw=canonical(m)
    _bounds(raw,bodies,cap)
    return Package(stage,sha(raw),raw,bodies[0],bodies[1] if len(bodies)==2 else None)


def make_package(scope,stage,result,docs,cap,*,prior=None,review_packet=None):
    return _make_package(_scope(scope),stage,result,docs,cap,prior=prior,review_packet=review_packet)


def _verify_readback(scope,stage,result,expected_pin,package,cap,*,prior=None,review_packet=None):
    """Independently recompute canonical manifest and all document semantics."""
    s=check_scope(scope)
    require(type(package) is Package and package.stage==stage and stage in STAGES
            and pin_nonzero(expected_pin) and package.pin==expected_pin
            and type(package.manifest) is bytes and sha(package.manifest)==expected_pin,
            'readback identity')
    bodies=(package.doc1,package.doc2) if stage=='REVIEW' else (package.doc1,)
    require(stage=='REVIEW' or package.doc2 is None,'readback roster')
    _bounds(package.manifest,bodies,cap)
    try:
        docs={n:json.loads(b) for n,b in zip(STAGES[stage],bodies)}
    except (ValueError,UnicodeError) as e:
        raise CandidateError('invalid document encoding') from e
    require(all(type(d) is dict for d in docs.values()),'document type')
    require(_make_package(s,stage,result,docs,cap,prior=prior,review_packet=review_packet)==package,
            'noncanonical or altered package')
    out={'stage':stage,'scope_sha':scope_digest(s),'result_sha256':result,'package_sha256':expected_pin}
    if stage=='REVIEW':
        out.update(binding_sha256=docs['binding.json']['binding_sha256'],
                   packet_sha256=docs['binding.json']['packet_sha256'],review_status=docs['binding.json']['status'])
    return out


def verify_readback(scope,stage,result,expected_pin,package,cap,*,prior=None,review_packet=None):
    return _verify_readback(_scope(scope),stage,result,expected_pin,package,cap,prior=prior,review_packet=review_packet)


class OutputSqlPort:
    """Fixed parameterized statements; role-specific injected transport.

    The transport must not combine actual credentials in a job. No dynamic SQL,
    arbitrary stage, seed, update, delete or retry. Candidate only.
    """
    def __init__(self, call):
        self.call=call

    def publish(self, scope,stage,result,docs,cap,*,prior=None,review_packet=None):
        s=_scope(scope);p=make_package(s,stage,result,docs,cap,prior=prior,review_packet=review_packet)
        args=(s['authorization_id'],scope_digest(s),result,_previous(s,stage,result,prior),p.manifest,p.doc1)
        if stage=='ANSWERS':
            pin=self.call('output_answer','SELECT cps_asset_output.publish_answers(%s,%s,%s,%s,%s,%s)',args)
        else:
            pin=self.call('output_publish','SELECT cps_asset_output.publish_result_review(%s,%s,%s,%s,%s,%s,%s,%s)',
                          (args[0],args[1],stage,*args[2:],p.doc2))
        require(pin==p.pin,'publication receipt mismatch')
        return pin

    def verify(self, scope,stage,result,pin,cap,*,prior=None,review_packet=None):
        return self.verify_documents(scope,stage,result,pin,cap,prior=prior,review_packet=review_packet)[0]

    def verify_documents(self, scope,stage,result,pin,cap,*,prior=None,review_packet=None):
        # Private verifier only. Delivery capability never receives these docs.
        s=_scope(scope)
        require(stage in STAGES and pin_nonzero(pin),'read scope')
        row=self.call('output_verify','SELECT * FROM cps_asset_output.read_package(%s,%s,%s)',
                      (s['authorization_id'],scope_digest(s),stage))
        require(type(row) is tuple and len(row)==4,'missing package')
        p=Package(stage,*row)
        verified=verify_readback(s,stage,result,pin,p,cap,prior=prior,review_packet=review_packet)
        bodies=(p.doc1,p.doc2) if stage=='REVIEW' else (p.doc1,)
        return verified,{n:json.loads(b) for n,b in zip(STAGES[stage],bodies)}

    def delivery(self, scope,verified,cap):
        """Narrow packet-only read, after independent verification."""
        s=_scope(scope)
        require(type(verified) is dict and verified.get('stage')=='REVIEW'
                and verified.get('scope_sha')==scope_digest(s) and verified.get('review_status')=='PENDING_HUMAN_REVIEW'
                and pin_nonzero(verified.get('package_sha256')) and pin_nonzero(verified.get('packet_sha256')),
                'delivery requires verified review')
        row=self.call('output_delivery','SELECT * FROM cps_asset_output.read_packet(%s,%s,%s)',
                      (s['authorization_id'],scope_digest(s),verified['package_sha256']))
        require(type(row) is tuple and len(row)==2 and type(row[1]) is bytes and
                type(cap) is int and 0<cap<=MAX_OBJECT and 0<len(row[1])<=cap and
                row[0]==verified['packet_sha256']==sha(row[1]),'delivery digest')
        p=json.loads(row[1])
        require(type(p) is dict and canonical(p)==row[1] and p.get('mode')=='SYNTHETIC_ONLY'
                and p.get('phase')=='DEV' and p.get('experiment')==EXPERIMENT,'packet identity')
        _packet_shape(p)
        require(bool(p['panels']),'no eligible review')
        return p


def finalize_result(scope,evidence,claim_head,result,pin,cap,reader,authority):
    s=_scope(scope)
    require(evidence.get('scope_sha')==scope_digest(s)
            and evidence.get('authorization_id')==s['authorization_id'] and pin_nonzero(claim_head),
            'control claim binding')
    receipt=reader.verify(s,'RESULT',result,pin,cap)
    require(authority.complete(evidence,claim_head,receipt['package_sha256'])==receipt['package_sha256'],
            'control completion receipt')
    return receipt


def live_entry(*args,**kwargs):
    raise CandidateError('LIVE_RELATIONAL_OUTPUT_DISABLED')
