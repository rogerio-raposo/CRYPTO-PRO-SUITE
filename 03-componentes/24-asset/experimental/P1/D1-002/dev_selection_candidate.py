"""Offline D1-002 two-stage orchestration candidate; synthetic fixtures only.

Reuses CP91 admission and DF01/CL01-03 selection primitives. No network,
production credentials, formal phase entry, actual locks or market data.
"""
from dataclasses import asdict, is_dataclass
from decimal import Decimal
from pathlib import Path
from itertools import product
from dev_analytical_candidate import (
    check_cells, decode, rows_from_blob, validate_fixture_cell, require, sha,
    formal_entry, CandidateError,
)
from phase_control_d1002 import canonical, digest, scope, EXPERIMENT
from synthetic_gate import read_spec, SPEC_SHA
from offline_pipeline import (
    GROUPS, compose_all, measured_detector_evidence, dev_references,
)
from selection_adapters import (
    CELLS, GRID, registry, detector_stage, structural_stage,
    StructuralAssessment, structural_neighbors, structural_edge,
)
from selection_fixture_gate import structural_fixture_gate
from scored_metrics import replay, single
from p1_profiles import canonical_profile_id

SPEC = Path(__file__).resolve().parent.parent / 'P1_D1_002_SYNTHETIC_FIXTURE_SPEC.json'


def plain(value):
    """Lossless tagged encoding for non-string keys and Decimal evidence."""
    if is_dataclass(value):
        return plain(asdict(value))
    if isinstance(value, Decimal):
        return {'decimal': str(value)}
    if isinstance(value, dict):
        if all(type(k) is str for k in value):
            return {k: plain(v) for k, v in value.items()}
        return {'entries': [[plain(k), plain(v)] for k, v in sorted(
            value.items(), key=lambda kv: canonical(plain(kv[0])))]}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if value is None or type(value) in (bool, int, str):
        return value
    raise CandidateError('unsupported evidence type')


def _read_fixture(manifest, pin, identity, ledger, read_blob):
    m = decode(manifest, pin)
    require(m['mode'] == 'SYNTHETIC_ONLY' and m['experiment'] == EXPERIMENT
            and m['phase'] == 'DEV' and m['formal_execution_authorized'] is False
            and m['identity'] == identity and type(identity) is str
            and identity.startswith('FIXTURE-'), 'not synthetic DEV')
    by, gm = check_cells(m['cells'], m['gap_lists'])
    require(all(c['dataset_version'] == f'FIXTURE-{c["asset"]}-{c["segment"]}'
                for c in by.values()), 'synthetic version')
    ledger.claim(identity, pin)
    cells = {}
    for k, c in sorted(by.items()):
        a, b = (rows_from_blob(read_blob(c[n]['path']), c[n])
                for n in ('audit', 'analytical'))
        islands = validate_fixture_cell(c, gm[k[0], k[2]], a, b)
        cells[k] = {'rows': b, 'sha256': digest(b), 'islands': len(islands),
                    'coverage': c['coverage']}
    return cells


def _structure(spec, tf, method, retained, cells):
    """Measure complete retained-detector grid; preserve per-cell support."""
    ds = registry(tf, method)
    gates = structural_fixture_gate(spec, tf, method, retained)
    expected = set(product(retained, GRID))
    require(len(gates) == len(expected) and
            {(g['detector'], g['parameters']) for g in gates} == expected,
            'incomplete integrated fixture grid')
    assessments, evidence, edges = [], {}, {}
    # Retain only one detector's full runs at once for adjacency comparisons.
    for d in retained:
        runs = {}
        for g in (x for x in gates if x['detector'] == d):
            p = g['parameters']
            cfg = dict(zip(('q', 'b', 'm'), p))
            pid = canonical_profile_id(method, tf, ds[d], cfg)
            cell_metrics = {}
            hard = unresolved = False
            for c in CELLS:
                source = cells[c]
                rows = source['rows']
                w = scope('DEV')[c[0], tf, c[1]]
                r = replay(rows, w, profile_id=pid, detector=ds[d], structural=cfg)
                s = single(rows, r, w)
                require(s['counts']['scored_bars'] == source['coverage']['score_kept']
                        and r['analysis_island_count'] == source['islands'],
                        'scored exposure or island mismatch')
                hard |= s['hard_blocker']
                unresolved |= (s['counts']['scored_bars'] == 0 or
                               s['regimes']['INDETERMINATE'] == s['counts']['scored_bars'])
                cell_metrics[c] = s | {'run_sha256': r['run_sha256']}
                runs[p, c] = r
            status = ('REJECTED' if hard or g['gate'] != 'PASS' else
                      'INCONCLUSIVE' if unresolved else 'ADMISSIBLE')
            assessments.append(StructuralAssessment(
                d, p, status, None if g['worst_deadline'] is None else Decimal(g['worst_deadline']),
                0 if status == 'ADMISSIBLE' else None))
            evidence[pid] = {'fixture': g, 'cells': cell_metrics,
                             'references': dev_references({c: v['metrics'] for c, v in cell_metrics.items()}),
                             'status': status}
        for a, b in structural_neighbors():
            edges[d, a, b] = {
                c: structural_edge(cells[c]['rows'], scope('DEV')[c[0], tf, c[1]],
                                   runs[a, c], runs[b, c])['observations']
                for c in CELLS}
    return assessments, edges, evidence


def _groups(spec, cells, *, detector_measure=None):
    require(set(cells) == set(scope('DEV')), 'incomplete DEV scope')
    detector_measure = measured_detector_evidence if detector_measure is None else detector_measure
    data = {tf: {(a, s): cells[a, tf, s] for a, s in CELLS} for tf in ('4h', '1d')}
    detector_results, group_results, evidence = {}, {}, {}
    for tf, method in GROUPS:
        ev, edges = detector_measure(spec, tf, method, data[tf])
        require(set(ev) == set(registry(tf, method)) and
                all(set(v['cells']) == set(CELLS) for v in ev.values()),
                'incomplete detector evidence')
        d = detector_stage(tf, method, ev, edges)
        detector_results[tf, method] = d
        evidence[tf, method] = {'detectors': ev, 'detector_edges': edges}
    # All detector groups are evaluated before any structural replay.
    for tf, method in GROUPS:
        d = detector_results[tf, method]
        result = {'scope': 'OFFLINE_REHEARSAL', 'timeframe': tf, 'method': method,
                  'detector_stage': d, 'candidates': ()}
        if d['status'] == 'NO_ELIGIBLE_CANDIDATES':
            result['status'] = 'NO_ADMISSIBLE_PROFILE'
        elif d['status'] != 'DIAGNOSTIC_REPRESENTATIVES':
            result.update(status='INCONCLUSIVE', reason='DETECTOR_STAGE')
        else:
            ids = {'|'.join(k): k for k in registry(tf, method)}
            retained = tuple(ids[c] for c in d['selected'])
            require(1 <= len(retained) <= 3 and len(set(retained)) == len(retained),
                    'invalid retained detector set')
            a, e, profiles = _structure(spec, tf, method, retained, data[tf])
            evidence[tf, method].update(structural_assessments=a,
                                         structural_edges=e, profiles=profiles)
            s = structural_stage(tf, method, retained, a, e)
            result['structural_stage'] = s
            if s['status'] == 'DIAGNOSTIC_FRONT':
                result.update(status='DIAGNOSTIC_PROPOSAL', candidates=s['selected'])
            elif s['status'] == 'NO_ADMISSIBLE_PROFILE':
                result['status'] = s['status']
            else:
                result.update(status='INCONCLUSIVE', reason='STRUCTURAL_STAGE')
        group_results[tf, method] = result
    return compose_all(group_results), group_results, evidence


def execute_fixture_selection(manifest, pin, identity, ledger, read_blob):
    """Claim once, validate every blob, then run the six frozen groups.

    Returned evidence is diagnostic only. A candidate lock and private human
    review remain disabled; no status is a formal DEV decision.
    """
    spec = read_spec(SPEC)
    cells = _read_fixture(manifest, pin, identity, ledger, read_blob)
    result = _result(spec,cells,identity,pin,mode='SYNTHETIC_ONLY')
    ledger.finish(identity, result['result_sha256'])
    return result


def _result(spec,cells,identity,pin,*,mode,detector_measure=None,context=None):
    selection, groups, evidence = (_groups(spec,cells) if detector_measure is None
                                    else _groups(spec,cells,detector_measure=detector_measure))
    body = plain({'experiment': EXPERIMENT, 'mode': mode, 'phase': 'DEV',
                  'identity': identity, 'manifest_sha256': pin, 'fixture_spec_sha256': SPEC_SHA,
                  'selection': selection, 'groups': groups, 'evidence': evidence,
                  'candidate_lock': None, 'review_status': 'NOT_AUTHORIZED',
                  'formal_execution_authorized': False})
    if context is not None:body['admission']=context
    return body | {'result_sha256': sha(canonical(body))}
