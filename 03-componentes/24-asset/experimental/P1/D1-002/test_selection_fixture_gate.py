import unittest
from selection_fixture_gate import structural_fixture_gate
from selection_adapters import registry
from synthetic_gate import read_spec
from test_structural import SPEC

class GateTest(unittest.TestCase):
    def test_explicit_detector_full_grid(self):
        spec=read_spec(SPEC)
        d=next(iter(registry("4h","M1")))
        rows=structural_fixture_gate(spec,"4h","M1",[d])
        self.assertEqual(len(rows),18)
        self.assertTrue(all(len(r["fixtures"])==16 and len(r["unit_gates"])==3 for r in rows))
        self.assertTrue(all(r["gate"]=="PASS" for r in rows))
        self.assertTrue(all(r["worst_deadline"]<=0 for r in rows))
        with self.assertRaises(ValueError):structural_fixture_gate(spec,"4h","M1",[("999",)])

if __name__=="__main__":unittest.main()
