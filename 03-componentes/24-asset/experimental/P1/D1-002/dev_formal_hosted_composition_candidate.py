"""Inactive staged formal DEV composition. No network client or credential reader.

Each function is an injected, offline-testable role contract. Trusted admission,
job provenance and separate private human submission must be bound by a future
authorized hosted entry. Never pass private output or candles through job outputs.
No automatic retry, adjudication, phase transition or candidate lock.
"""
from dev_formal_flow_candidate import (
    authorize_formal_plan, _admitted_cells_recipe, _selection_recipe, _review_recipe,
    _result_scope, _control_complete, receipt_body, verify_signed_receipt,
)
from dev_formal_ports_candidate import activation_candidate, claim_pin, ControlPortCandidate, FormalOutputCandidate
from dev_formal_flow_candidate import ControlStateReader
from dev_formal_terminal_candidate import (
    verify_result_stage, sign_stage, complete_stage, publish_stage,
)
from dev_runtime_candidate import (
    require, check_scope, canonical, sha, pin_nonzero, scope_digest,
    real_input_inventory, ScopedS3, PREPARED, CandidateError,
)
from dev_analytical_candidate import verify_real_metadata, ANCHOR
from dev_preflight_candidate import read_manifest
from review_package import read_answers
from dev_relational_output_candidate import _packet_shape
import io

LIVE_ENABLED = False

JOBS = {
    'admit': ((), ('github_read',)),
    'claim': (('admit',), ('analytic_claim',)),
    'claim_read': (('admit', 'claim'), ('analytic_verify',)),
    'result_write': (('admit', 'claim_read'), ('prepared_s3_ro', 'output_publish')),
    'result_verify': (('admit', 'claim_read', 'result_write'), ('output_verify',)),
    'sign': (('admit', 'result_write', 'result_verify'), ('runtime_signer',)),
    'complete': (('admit', 'sign'), ('analytic_finalize',)),
    'terminal_read': (('admit', 'sign', 'complete'), ('analytic_verify',)),
    'receipt_publish': (('admit', 'sign', 'terminal_read'), ('git_publisher',)),
    'review_write': (('admit', 'sign', 'terminal_read', 'receipt_publish'), ('prepared_s3_ro', 'output_publish', 'github_read')),
    'review_verify': (('admit', 'sign', 'terminal_read', 'receipt_publish', 'review_write'), ('output_verify', 'github_read')),
    'delivery': (('admit', 'sign', 'terminal_read', 'receipt_publish', 'review_verify'), ('output_delivery', 'github_read')),
}


def admit(s, owner, owner_pin, now, api_run, *, identity, freeze, freeze_pin,
          decision, receipt, provenance, control_seed, output_seed):
    plan = authorize_formal_plan(s, owner, owner_pin, now, api_run,
        identity=identity, freeze=freeze, freeze_pin=freeze_pin,
        decision=decision, receipt=receipt, provenance=provenance)
    return activation_candidate(s, plan, control_seed, output_seed)


def _scope(a):
    s = check_scope(a['scope'])
    require(a['live_enabled'] is False and s['purpose'] == 'FORMAL_DEV_ANALYSIS'
            and a['claim_head'] == claim_pin(s, a['evidence']), 'formal candidate activation')
    return s


def check_hosted_jobs(a, stage, api_jobs):
    """Authenticated attempt-specific GET response (not a dispatch assertion)."""
    s = _scope(a)
    require(stage in JOBS and type(api_jobs) is dict and
            set(api_jobs) == {'total_count','jobs'} and type(api_jobs['jobs']) is list
            and api_jobs['total_count'] == len(api_jobs['jobs']) <= len(JOBS), 'formal job inventory')
    jobs, ids = {}, set()
    for j in api_jobs['jobs']:
        name = j.get('name')
        require(name in JOBS and name not in jobs and type(j.get('id')) is int
                and j['id'] > 0 and j['id'] not in ids and
                j.get('run_id') == a['evidence']['run_id'] and j.get('run_attempt') == 1
                and j.get('head_sha') == s['runner_sha'], 'formal job identity')
        jobs[name] = j; ids.add(j['id'])
    require(stage in jobs and jobs[stage].get('status') == 'in_progress'
            and jobs[stage].get('conclusion') is None, 'active formal job identity')
    for need in JOBS[stage][0]:
        require(need in jobs and jobs[need].get('status') == 'completed'
                and jobs[need].get('conclusion') == 'success', 'formal job predecessor')
    return JOBS[stage][1]


def bind_stage(a, stage, needs, api_jobs, provider):
    """No credentials before exact stage and authenticated needs reconciliation.
    No provider in this module; role construction stays in a future hosted binding.
    """
    require(stage != 'admit' and stage in JOBS and type(needs) is dict
            and set(needs) == set(JOBS[stage][0]), 'formal needs roster')
    require(needs['admit'] == {'scope_sha': scope_digest(_scope(a)),
                               'approval_sha': a['evidence']['approval_sha']},
            'formal admission output binding')
    roles = check_hosted_jobs(a, stage, api_jobs)
    return {role: provider(role) for role in roles}


def claim_stage(a, authority):
    _scope(a)
    require(authority.claim() == a['claim_head'], 'durable claim')
    return a['claim_head']


def claim_read_stage(a, control_reader):
    _scope(a)
    state = control_reader()
    _claimed(a, state)
    return state


def _claimed(a, state):
    _scope(a)
    require(state == a['evidence'] | {'claim_head': a['claim_head'],
                'status': 'CLAIMED', 'package_sha256': None}, 'independent claim required')


def _cells(a, decision, receipt, provenance, aws_factory):
    # Factory invocation occurs only after caller checked the claimed or
    # authenticated COMPLETE state. Bounded RO adapter is injected separately.
    s = _scope(a)
    by, _, allowed = real_input_inventory(decision)
    require(len(by) == 32 and len(allowed) == 64 and
            sum(allowed.values()) == 3082322, 'exact formal input roster')
    aws = aws_factory()
    manifest = read_manifest(aws)
    verify_real_metadata(decision, manifest, receipt, provenance, anchor=ANCHOR)
    ro = ScopedS3(aws, 'RO', allowed)
    blobs = {}
    for _, cell in sorted(by.items()):
        for kind in ('audit', 'analytical'):
            ref = cell[kind]
            key = PREPARED + ref['path']
            require(key not in blobs, 'duplicate source key')
            blobs[key] = ro.get(key, ref['stored_bytes'], ref['stored_sha256'])
    require(set(blobs) == set(allowed), 'complete input')
    return _admitted_cells_recipe(s, decision, manifest, receipt, provenance, blobs)


def result_stage(a, state, *, decision, receipt, provenance, aws_factory, writer):
    s = _scope(a)
    _claimed(a, state)
    cells = _cells(a, decision, receipt, provenance, aws_factory)
    result = _selection_recipe(s, cells, a['evidence'], a['claim_head'], decision)
    _result_scope(s, result)
    h = result['result_sha256']
    pin = writer.publish('RESULT', h, {'result.json': result}, state)
    return {'evidence': a['evidence'], 'claim_head': a['claim_head'],
            'result_sha256': h, 'package_sha256': pin,
            'input_sha256': result['admission']['input_sha256']}


def terminal_read_stage(a, terminal, control_reader):
    s = _scope(a)
    d, v = terminal['dispatch'], terminal['verified']
    require(d['evidence'] == a['evidence'] and d['claim_head'] == a['claim_head'],
            'terminal activation')
    verify_signed_receipt(terminal['raw'], terminal['pin'],
                          receipt_body(s, d, v), a['signer_public'])
    state = control_reader()
    _control_complete(s, d, state)
    return state


def _terminal(a, terminal, state, publication, anchor):
    s = _scope(a)
    d, v = terminal['dispatch'], terminal['verified']
    require(d['evidence'] == a['evidence'] and d['claim_head'] == a['claim_head'],
            'terminal activation')
    _control_complete(s, d, state)
    r = verify_signed_receipt(terminal['raw'], terminal['pin'],
                              receipt_body(s, d, v), a['signer_public'])
    require(publication == {'receipt_pin': terminal['pin'], 'commit': publication.get('commit'),
                            'verified': v} and pin_nonzero(publication['commit'], 40)
            and anchor.read(publication['commit'], terminal['pin']) == terminal['raw'],
            'published receipt required')
    return s, d, v, r


def review_stage(a, terminal, state, publication, *, anchor, decision, receipt,
                 provenance, aws_factory, writer):
    # Recompute from the same exact admitted bytes. This avoids giving the
    # review writer a verifier login or transferring an unblinded RESULT via
    # a GitHub job output. Reject any nondeterminism before review publication.
    s, d, v, r = _terminal(a, terminal, state, publication, anchor)
    cells = _cells(a, decision, receipt, provenance, aws_factory)
    result = _selection_recipe(s, cells, a['evidence'], a['claim_head'], decision)
    _result_scope(s, result)
    require(result['result_sha256'] == d['result_sha256'], 'verified result digest')
    if result['selection']['status'] != 'DIAGNOSTIC_PROPOSAL':
        return {'status': 'NO_REVIEW_ELIGIBLE', 'result_sha256': d['result_sha256']}
    binding, packet = _review_recipe(s, cells, result, r, state, decision)
    pin = writer.publish('REVIEW', d['result_sha256'],
             {'binding.json': binding, 'packet.json': packet}, state, prior=v, terminal=terminal)
    return {'status': binding['status'], 'result_sha256': d['result_sha256'],
            'package_sha256': pin}


def review_verify_stage(a, terminal, state, publication, review, *, anchor, reader):
    _, d, v, _ = _terminal(a, terminal, state, publication, anchor)
    require(review['result_sha256'] == d['result_sha256'] and
            review['status'] in ('PENDING_HUMAN_REVIEW','HOLD_NO_ELIGIBLE_CASE'),
            'review stage')
    proof = reader.verify('REVIEW', d['result_sha256'], review['package_sha256'],
                          state, prior=v, terminal=terminal)
    require(proof['review_status'] == review['status'], 'review status')
    return proof


def delivery_stage(a, terminal, state, publication, verified, *, anchor, delivery):
    _terminal(a, terminal, state, publication, anchor)
    return delivery.delivery(verified, state, terminal)


def render_private_packet(packet, verified):
    """In-memory delivery only; no temp public artifact; caller authenticates recipient."""
    _packet_shape(packet)
    require(packet['mode'] == 'REAL_DEV_ANALYTICAL_CANDIDATE' and
            packet['phase'] == 'DEV' and bool(packet['panels']) and
            sha(canonical(packet)) == verified['packet_sha256'] and
            verified['review_status'] == 'PENDING_HUMAN_REVIEW', 'blinded packet')
    from matplotlib.backends.backend_pdf import PdfPages
    from review_package import render_page
    pdf = io.BytesIO()
    with PdfPages(pdf) as pages:
        for panel in packet['panels']:
            render_page(pages, panel, mode=packet['mode'])
    return pdf.getvalue(), packet['answer_template']


def _answer_binding(a, terminal, state, publication, verified, packet, anchor):
    s, d, _, _ = _terminal(a, terminal, state, publication, anchor)
    require(verified.get('stage') == 'REVIEW' and verified.get('scope_sha') == scope_digest(s)
            and verified.get('result_sha256') == d['result_sha256']
            and verified.get('review_status') == 'PENDING_HUMAN_REVIEW'
            and pin_nonzero(verified.get('package_sha256'))
            and pin_nonzero(verified.get('binding_sha256'))
            and sha(canonical(packet)) == verified.get('packet_sha256'), 'review binding')
    _packet_shape(packet)
    require(packet['mode'] == s['mode'] and packet['phase'] == 'DEV'
            and bool(packet['panels']), 'answer packet')
    return s, d


def answers_stage(a, terminal, state, publication, verified, packet, *,
                  anchor, authenticated_submission, writer):
    """Separate post-delivery invocation; private channel authentication is injected.
    The channel must bind actual owner, scope, packet, and exact CSV; no synthetic
    default and no ability to infer or manufacture responses.
    """
    s, d = _answer_binding(a, terminal, state, publication, verified, packet, anchor)
    submission = authenticated_submission()
    require(type(submission) is dict and set(submission) ==
            {'reviewer','scope_sha','review_package_sha','packet_sha','csv'}
            and submission['reviewer'] == 'rogerio-raposo'
            and submission['scope_sha'] == scope_digest(s)
            and submission['review_package_sha'] == verified['package_sha256']
            and submission['packet_sha'] == verified['packet_sha256']
            and type(submission['csv']) is str and 0 < len(submission['csv'].encode()) <= a['cap'],
            'authenticated submitted answers')
    csv = submission['csv']
    parsed = read_answers(csv, packet['manifests'])
    doc = {'experiment': s['experiment'], 'mode': s['mode'], 'phase': 'DEV',
           'identity': s['authorization_id'], 'binding_sha256': verified['binding_sha256'],
           'packet_sha256': verified['packet_sha256'], 'raw_csv': csv, 'answers': parsed,
           'status': 'REVIEW_CAPTURED_PENDING_ADJUDICATION', 'candidate_lock': None,
           'formal_execution_authorized': False}
    doc['receipt_sha256'] = sha(canonical(doc))
    pin = writer.publish('ANSWERS', d['result_sha256'], {'answers.json': doc}, state,
                         prior=verified, review_packet=packet, terminal=terminal)
    return {'status': doc['status'], 'package_sha256': pin}


def answers_verify_stage(a, terminal, state, publication, verified, packet, answers, *, anchor, reader):
    _, d = _answer_binding(a, terminal, state, publication, verified, packet, anchor)
    require(answers['status'] == 'REVIEW_CAPTURED_PENDING_ADJUDICATION', 'answer status')
    return reader.verify('ANSWERS', d['result_sha256'], answers['package_sha256'], state,
                         prior=verified, review_packet=packet, terminal=terminal)


def _wire_terminal(t):
    return {k:v for k,v in t.items() if k != 'raw'} | {'raw_hex':t['raw'].hex()}


def _unwire_terminal(t):
    require(type(t) is dict and set(t) == {'dispatch','verified','raw_hex','pin'}
            and type(t['raw_hex']) is str and 0 < len(t['raw_hex']) <= 32768,
            'terminal wire')
    return {k:v for k,v in t.items() if k != 'raw_hex'} | {'raw':bytes.fromhex(t['raw_hex'])}


def dispatch_stage(a, stage, needs, api_jobs, provider, *, source_metadata=None,
                   expected_anchor_head=None, private_delivery=None):
    """Stage dispatcher with injected authenticated providers, no active entry.
    Provider maps only fixed role names to scoped transports; inputs here are
    trusted-host-bound metadata, not user workflow_dispatch parameters.
    Returns metadata only. Delivery is sent to an injected private sink.
    """
    s = _scope(a)
    if stage == 'result_write':
        _claimed(a, needs['claim_read'])
    ports = bind_stage(a, stage, needs, api_jobs, provider)
    def control(role):
        return ControlPortCandidate(a,ports[role])
    def output(role):
        return FormalOutputCandidate(a,ports[role])
    def source():
        require(type(source_metadata) is dict and set(source_metadata) ==
                {'decision','receipt','provenance'}, 'pinned metadata roster')
        return source_metadata | {'aws_factory':ports['prepared_s3_ro'],
                                  'writer':output('output_publish')}
    if stage == 'claim':
        return {'claim_head':claim_stage(a,control('analytic_claim'))}
    if stage == 'claim_read':
        require(needs['claim']=={'claim_head':a['claim_head']},'claim predecessor')
        return claim_read_stage(a,ControlStateReader(ports['analytic_verify'],s['authorization_id']))
    if stage == 'result_write':
        return result_stage(a,needs['claim_read'],**source())
    if stage == 'result_verify':
        return verify_result_stage(a,needs['result_write'],reader=output('output_verify'),
                                   control_reader=lambda:needs['claim_read'])
    if stage == 'sign':
        return _wire_terminal(sign_stage(a,needs['result_write'],needs['result_verify'],ports['runtime_signer']))
    terminal = _unwire_terminal(needs['sign'])
    if stage == 'complete':
        return {'package_sha256':complete_stage(a,terminal,control('analytic_finalize'))}
    if stage == 'terminal_read':
        require(needs['complete']=={'package_sha256':terminal['dispatch']['package_sha256']},'completion predecessor')
        return terminal_read_stage(a,terminal,ControlStateReader(ports['analytic_verify'],s['authorization_id']))
    state = needs['terminal_read']
    if stage == 'receipt_publish':
        return publish_stage(a,terminal,control_reader=lambda:state,
                             anchor=ports['git_publisher'],expected_head=expected_anchor_head)
    anchor=ports['github_read']; publication=needs['receipt_publish']
    if stage == 'review_write':
        return review_stage(a,terminal,state,publication,anchor=anchor,**source())
    if stage == 'review_verify':
        review=needs['review_write']
        if review.get('status')=='NO_REVIEW_ELIGIBLE':
            _,d,_,_=_terminal(a,terminal,state,publication,anchor)
            require(review=={'status':'NO_REVIEW_ELIGIBLE','result_sha256':d['result_sha256']},'no review identity')
            return review
        return review_verify_stage(a,terminal,state,publication,review,anchor=anchor,reader=output('output_verify'))
    if stage == 'delivery':
        verified=needs['review_verify']
        if verified.get('status')=='NO_REVIEW_ELIGIBLE' or verified.get('review_status')=='HOLD_NO_ELIGIBLE_CASE':
            _terminal(a,terminal,state,publication,anchor)
            return {'status':'NO_REVIEW_DELIVERY'}
        packet=delivery_stage(a,terminal,state,publication,verified,anchor=anchor,delivery=output('output_delivery'))
        require(callable(private_delivery),'authenticated private delivery required')
        # Packet must never become a GitHub job output. Sink acknowledgement
        # contains only the exact verified packet digest.
        require(private_delivery(packet,verified)==verified['packet_sha256'],'private delivery acknowledgement')
        return {'status':'PENDING_HUMAN_REVIEW','packet_sha256':verified['packet_sha256']}
    raise CandidateError('unknown formal stage')


def live_entry(*args, **kwargs):
    raise CandidateError('FORMAL_HOSTED_ENTRY_DISABLED_PENDING_FREEZE_AND_AUTHORIZATION')


if __name__ == '__main__':
    live_entry()
