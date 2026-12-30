import copy
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dev_selection_candidate import *
from dev_analytical_candidate import FixtureLedger
from test_dev_analytical_candidate import fixture
from scored_metrics import ratio
from selection_adapters import edge_population, Observation
from decimal import Decimal as D


class TestSelectionCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.blobs = fixture()

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.ledger = FixtureLedger(Path(t.name) / 'claims.sqlite')
        self.reads = []

    def read(self, p):
        self.reads.append(p)
        return self.blobs[p]

    def execute(self, m=None, reader=None):
        m = self.m if m is None else m
        raw = canonical(m)
        return execute_fixture_selection(raw, sha(raw), 'FIXTURE-CP91',
                                         self.ledger, reader or self.read)

    def test_all_artifacts_before_compute_and_claim_consumed(self):
        last = sorted(self.m['cells'], key=lambda c: (c['asset'], c['timeframe'], c['segment']))[-1]['analytical']['path']
        def corrupt(p):
            return self.read(p) + (b'X' if p == last else b'')
        with patch('dev_selection_candidate._groups', side_effect=AssertionError('early compute')):
            with self.assertRaises(CandidateError):
                self.execute(reader=corrupt)
            self.assertEqual(len(self.reads), 64)
            with self.assertRaises(CandidateError):
                self.execute()
        self.assertEqual(len(self.reads), 64)

    def test_phase_scope_denied(self):
        for field, val in [('phase', 'VAL'), ('phase', 'HOLDOUT'),
                           ('mode', 'REAL_DEV'), ('formal_execution_authorized', True)]:
            with self.subTest(field=field), self.assertRaises(CandidateError):
                self.execute(self.m | {field: val})
        self.assertEqual(self.reads, [])

    def test_full_groups_and_two_stage_wiring(self):
        calls = []
        def detector(spec, tf, method, cells):
            self.assertEqual(len(self.reads), 64)
            self.assertEqual(set(cells), set(CELLS))
            calls.append(('detector', tf, method))
            # Fabricated selection evidence, not detector measurement.
            ev = {}
            for j, d in enumerate(registry(tf, method)):
                passed = method == 'M2' and j == 0
                m = {'SwingDensity': ratio(10, 600, 1000, 540, 'TWO_SIDED'),
                     'ConfirmationDelayMedian': ratio(10, 5, 1, 5, 'UPPER')}
                ev[d] = {'synthetic': {'gate': 'PASS' if passed else 'FAIL',
                                      'worst_deadline': -1, 'forbidden': 0, 'extra': 0},
                         'integrity': 'PASS', 'cells': {c: m for c in CELLS}}
            # Deliberately complete non-M2 original neighbor population.
            edges = {edge: {c: (D(0), D(0)) for c in CELLS}
                     for edge in edge_population(tf, method, {})['edges']}
            return ev, edges

        def structure(spec, tf, method, ret, cells):
            self.assertEqual(sum(x[0] == 'detector' for x in calls), 6)
            self.assertEqual(method, 'M2')
            self.assertEqual(len(ret), 1)
            d = ret[0]
            calls.append(('structure', tf, method))
            a = [StructuralAssessment(d, p, 'ADMISSIBLE', D(j), 0)
                 for j, p in enumerate(GRID)]
            o = Observation(D(0), 'VALID')
            e = {(d, x, y): {c: (o, o, o) for c in CELLS}
                 for x, y in structural_neighbors()}
            return a, e, {}

        with patch('dev_selection_candidate.measured_detector_evidence', side_effect=detector), \
             patch('dev_selection_candidate._structure', side_effect=structure):
            r = self.execute()
        self.assertEqual(len([c for c in calls if c[0] == 'detector']), 6)
        self.assertEqual(len([c for c in calls if c[0] == 'structure']), 2)
        self.assertEqual(r['selection']['status'], 'DIAGNOSTIC_PROPOSAL')
        self.assertEqual(len(r['selection']['candidates']), 2)
        self.assertIsNone(r['candidate_lock'])
        self.assertFalse(r['formal_execution_authorized'])
        self.assertEqual(r['result_sha256'], sha(canonical({k: v for k, v in r.items() if k != 'result_sha256'})))
        with sqlite3.connect(self.ledger.path) as db:
            self.assertEqual(db.execute('SELECT status,result FROM claims').fetchone(),
                             ('COMPLETE', r['result_sha256']))
        with self.assertRaises(CandidateError):
            self.execute()

    def test_measured_structural_grid(self):
        from dev_selection_candidate import _structure
        from offline_pipeline import fixture_cells
        from scored_metrics import validate_records
        spec = read_spec(SPEC)
        tf = '1d'
        cells = fixture_cells(spec, tf)
        for (asset, segment), c in cells.items():
            w = scope('DEV')[asset, tf, segment]
            c['coverage'] = {'score_kept': sum(x['open_time_us'] >= w.start_us for x in c['rows'])}
            c['islands'] = len(validate_records(c['rows'], w))
        det = next(iter(registry(tf, 'M2')))
        a, e, p = _structure(spec, tf, 'M2', (det,), cells)
        self.assertEqual(len(a), 18)
        self.assertEqual(len(e), 33)
        self.assertEqual(len(p), 18)
        self.assertTrue(all(set(x['cells']) == set(CELLS) for x in p.values()))
        self.assertTrue(all(x['references'] and all(
            'run_sha256' in v and 'counts' in v and 'metrics' in v
            for v in x['cells'].values()) for x in p.values()))
        self.assertTrue(all(set(c) == set(CELLS) for c in e.values()))

    def test_formal_entry_denied(self):
        with self.assertRaises(CandidateError):
            formal_entry(self.read)
        self.assertEqual(self.reads, [])

if __name__ == '__main__':
    unittest.main()
