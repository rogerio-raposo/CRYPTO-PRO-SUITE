"""Ten CP160 artificial fixture groups, no network and no market computation."""
from copy import deepcopy
import unittest
from csm_interface import inspect, FIELDS, LABELS, OK, UNKNOWN, BAD


def meta(id):
    return dict(artificial=True, record_id=id, revision="r1", source="synthetic",
                method="declared", profile="fixture", maturity="artificial",
                evidence_refs=["e2", "e1"], limitations=["l2", "l1"],
                market="spot", horizon="4h", operation="analysis", asset="TEST",
                observed_at=10, available_at=12, valid_from=12, valid_until=30)


def fixture():
    core = dict(snapshot_id="core1", asset="TEST", market="spot", horizon="4h",
                operation="analysis", cut=20, hard_gate="WITHHELD",
                data_sufficiency="PARTIAL", lifecycle="Confirmed",
                confidence={"scope":"setup","level":"C2"}, bias="opaque")
    context = dict(meta("ctx"), provider="Capital Rotation PRO", mode="Full",
                   universe="fixture universe", applicability_ref="mapping1")
    context["fields"] = {k: dict(meta(k), availability="AVAILABLE", value=f"supplied-{k}",
                                 context_id="ctx", context_revision="r1") for k in FIELDS}
    context["fields"]["confidence"]["value"] = {"scope":"market","level":"HIGH","scale":"upstream"}
    result = dict(meta("alignment"), availability="AVAILABLE", value="Aligned",
                  intrinsic_id="core1", context_id="ctx", context_revision="r1",
                  field_refs=["regime","breadth"])
    rs = dict(meta("rs"), availability="AVAILABLE", value=0, intrinsic_id="core1",
              context_id="ctx", context_revision="r1", field_refs=["leadership"],
              benchmark_id="B1", benchmark_definition="fixture benchmark",
              benchmark_market="spot", benchmark_horizon="4h", window="W1",
              benchmark_window="W1", units="fixture-unit", benchmark_comparable=True,
              benchmark_clock=dict(observed_at=10, available_at=12, valid_from=12, valid_until=30))
    return dict(artificial=True, mode="Full", intrinsic=core, context=context,
                alignment=result, relative_strength=rs)


class TestCSM(unittest.TestCase):
    def check_core(self, m, o):
        self.assertEqual(o["intrinsic"], m["intrinsic"])
        self.assertEqual(o["raw"], m)

    def test_T01_full(self):
        m = fixture(); o = inspect(m)
        self.check_core(m, o)
        self.assertEqual(o["admitted_mode"], "Full")
        self.assertEqual(o["fields"], m["context"]["fields"])
        self.assertEqual(o["alignment"], m["alignment"])
        self.assertEqual(o["relative_strength"], m["relative_strength"])

    def test_T02_missing_and_zero(self):
        m = fixture(); m["context"] = None; m["mode"] = "not evaluated"
        o = inspect(m); self.check_core(m,o)
        self.assertEqual(o["fields"], {}); self.assertIsNone(o["alignment"])
        m = fixture(); f = m["context"]["fields"]
        f["breadth"]["value"] = 0; f["leadership"]["value"] = []
        f["regime"].update(availability="UNAVAILABLE", value=None)
        del f["rotation"]; o = inspect(m)
        self.assertEqual(o["fields"]["breadth"]["value"],0)
        self.assertEqual(o["fields"]["leadership"]["value"],[])
        self.assertNotIn("regime",o["fields"]); self.assertNotIn("rotation",o["fields"])
        self.assertIsNone(o["alignment"])
        f["regime"]["value"] = 0
        self.assertEqual(inspect(m)["diagnostics"]["regime"]["status"],BAD)

    def test_T03_provider_lite(self):
        for mode, source, declared in [("Full","BTC/ETH","Full"),("Full","Capital Rotation PRO","Lite"),("Lite","Capital Rotation PRO","Lite")]:
            with self.subTest(mode=mode,source=source,declared=declared):
                m=fixture(); m["mode"]=mode; m["context"].update(provider=source,mode=declared)
                o=inspect(m); self.check_core(m,o)
                self.assertEqual(o["fields"],{}); self.assertIsNone(o["admitted_mode"])
                self.assertIsNone(o["alignment"])

    def test_T04_clock_scope_provenance(self):
        for change in [dict(available_at=21),dict(valid_until=19),dict(horizon="1d"),dict(operation="other"),dict(applicability_ref=None),dict(source=None)]:
            with self.subTest(change=change):
                m=fixture(); m["context"].update(change); o=inspect(m)
                self.check_core(m,o); self.assertEqual(o["fields"],{})
        m=fixture(); m["context"]["fields"]["breadth"]["available_at"]=21
        o=inspect(m); self.assertNotIn("breadth",o["fields"]); self.assertIn("regime",o["fields"])

    def test_T05_supplied_labels(self):
        for label in LABELS:
            m=fixture(); m["alignment"]["value"]=label
            self.assertEqual(inspect(m)["alignment"],m["alignment"])
            for change in [dict(intrinsic_id="unknown"),dict(context_id=None),dict(horizon="1d"),dict(field_refs=[]),dict(context_revision="r0")]:
                n=deepcopy(m); n["alignment"].update(change)
                self.assertIsNone(inspect(n)["alignment"])
        m=fixture(); m["alignment"]=None; self.assertIsNone(inspect(m)["alignment"])

    def test_T06_noncompensation(self):
        for label in ("Aligned","Conflicting"):
            m=fixture(); m["alignment"]["value"]=label
            o=inspect(m); self.check_core(m,o)
            self.assertEqual(o["intrinsic"]["hard_gate"],"WITHHELD")
            self.assertEqual(o["intrinsic"]["lifecycle"],"Confirmed")

    def test_T07_confidence_separation(self):
        m=fixture(); o=inspect(m)
        self.assertEqual(o["intrinsic"]["confidence"]["level"],"C2")
        self.assertEqual(o["fields"]["confidence"]["value"]["level"],"HIGH")
        m["context"]["fields"]["confidence"].update(value=None,availability="NOT_EVALUATED")
        o=inspect(m); self.check_core(m,o); self.assertNotIn("confidence",o["fields"])
        self.assertIsNotNone(o["alignment"])

    def test_T08_rs_benchmark(self):
        m=fixture(); self.assertEqual(inspect(m)["relative_strength"]["value"],0)
        for change in [dict(benchmark_id=None),dict(benchmark_market="other"),dict(benchmark_window="W2"),dict(benchmark_horizon="1d"),dict(benchmark_comparable=False),dict(benchmark_clock=dict(observed_at=10,available_at=21,valid_from=12,valid_until=30))]:
            n=deepcopy(m); n["relative_strength"].update(change)
            self.assertIsNone(inspect(n)["relative_strength"])
        m["relative_strength"]=None; self.assertIsNone(inspect(m)["relative_strength"])

    def test_T09_local_dependencies(self):
        m=fixture(); m["context"]["fields"]["breadth"]["source"]=None
        o=inspect(m); self.check_core(m,o)
        self.assertIsNone(o["alignment"]); self.assertIsNotNone(o["relative_strength"])
        self.assertIn("leadership",o["fields"])
        m["context"]["fields"]["leadership"]["availability"]="UNAVAILABLE"
        m["context"]["fields"]["leadership"]["value"]=None
        o=inspect(m); self.assertIsNone(o["relative_strength"]); self.assertIn("regime",o["fields"])
        m["context"]=None; m["relative_strength"].update(context_id=None,context_revision=None,field_refs=[])
        self.assertIsNotNone(inspect(m)["relative_strength"])

    def test_T10_canonical_and_past(self):
        m=fixture(); original=deepcopy(m); o=inspect(m)
        n=deepcopy(m); n["context"]["fields"]=dict(reversed(list(n["context"]["fields"].items())))
        n["alignment"]["field_refs"].reverse(); n["context"]["evidence_refs"].reverse()
        self.assertEqual(inspect(n)["fixture_sha256"],o["fixture_sha256"])
        n["context"]["revision"]="r2"; self.assertNotEqual(inspect(n)["fixture_sha256"],o["fixture_sha256"])
        n["intrinsic"]["cut"]=11; self.assertEqual(inspect(n)["fields"],{})
        self.assertEqual(m,original); self.assertEqual(o["intrinsic"],original["intrinsic"])


if __name__ == "__main__":
    unittest.main()
