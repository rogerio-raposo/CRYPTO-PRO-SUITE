"""CP160 artificial context transport checks only; no analytical classifier."""
from copy import deepcopy
from replay import canonical_json_bytes, sha256_bytes

FIELDS = ("regime", "leadership", "breadth", "rotation", "persistence", "confidence", "provenance")
LABELS = {"Aligned", "Neutral", "Divergent-Idiosyncratic", "Conflicting"}
AVAIL = {"AVAILABLE", "UNAVAILABLE", "NOT_EVALUATED", "NOT_APPLICABLE"}
OK = "CONSISTENT_SUPPLIED_RECORD"
UNKNOWN = "UNVERIFIABLE_SUPPLIED_RECORD"
BAD = "INCONSISTENT_SUPPLIED_RECORD"


def present(x):
    return isinstance(x, str) and bool(x.strip())


def refs(x):
    return isinstance(x, list) and all(present(y) for y in x) and len(set(x)) == len(x)


def scope(r, core):
    return all(present(core.get(k)) and r.get(k) == core[k]
               for k in ("market", "horizon", "operation", "asset"))


def causal(r, cut):
    clocks = [r.get(k) for k in ("observed_at", "available_at", "valid_from", "valid_until")]
    if not all(type(t) is int and t >= 0 for t in [cut, *clocks]):
        return False
    observed, available, start, end = clocks
    return observed <= available <= cut and start <= cut <= end


def metadata(r):
    return (r.get("artificial") is True and all(present(r.get(k)) for k in
            ("record_id", "revision", "source", "method", "profile", "maturity"))
            and refs(r.get("limitations")) and refs(r.get("evidence_refs"))
            and bool(r["evidence_refs"]))


def field_check(row, core, context):
    if not isinstance(row, dict):
        return UNKNOWN, "missing field"
    a = row.get("availability")
    if a not in AVAIL or "value" not in row:
        return BAD, "invalid availability/value contract"
    if a != "AVAILABLE":
        if row["value"] is not None or not refs(row.get("limitations")) or not row["limitations"]:
            return BAD, "absent value or limitation inconsistent"
        return UNKNOWN, a
    if row["value"] is None:
        return BAD, "available null"
    if not metadata(row) or not scope(row, core) or not causal(row, core["cut"]):
        return UNKNOWN, "field scope/clock/provenance incomplete"
    if row.get("context_id") != context["record_id"] or row.get("context_revision") != context["revision"]:
        return UNKNOWN, "field context identity mismatch"
    return OK, "supplied field"


def derived_check(row, core, context, admitted, kind):
    if row is None:
        return UNKNOWN, "not supplied"
    if not isinstance(row, dict) or row.get("availability") not in AVAIL:
        return BAD, "invalid record"
    if row["availability"] != "AVAILABLE":
        return (UNKNOWN, row["availability"]) if row.get("value") is None and refs(row.get("limitations")) and row["limitations"] else (BAD, "inconsistent absence")
    if not metadata(row) or not scope(row, core) or not causal(row, core["cut"]):
        return UNKNOWN, "scope/clock/provenance incomplete"
    if not present(core.get("snapshot_id")) or row.get("intrinsic_id") != core["snapshot_id"]:
        return UNKNOWN, "intrinsic link unavailable"
    dependencies = row.get("field_refs")
    if not refs(dependencies) or (kind == "alignment" and not dependencies) or any(d not in admitted for d in dependencies):
        return UNKNOWN, "dependent context unavailable"
    if kind == "alignment" or dependencies or row.get("context_id") is not None or row.get("context_revision") is not None:
        if not context or row.get("context_id") != context["record_id"] or row.get("context_revision") != context["revision"]:
            return UNKNOWN, "context link unavailable"
    if kind == "alignment":
        if not isinstance(row.get("value"), str) or row["value"] not in LABELS:
            return BAD, "unknown supplied label"
    else:
        if (row.get("value") is None or not all(present(row.get(k)) for k in
            ("benchmark_id", "benchmark_definition", "benchmark_market", "benchmark_horizon", "window", "units"))
            or row.get("benchmark_market") != core.get("market")
            or row.get("benchmark_horizon") != core.get("horizon")
            or row.get("benchmark_window") != row["window"]
            or row.get("benchmark_comparable") is not True
            or not causal(row.get("benchmark_clock", {}), core["cut"])):
            return UNKNOWN, "benchmark missing or incomparable"
    return OK, "supplied result"


def _normalized(message):
    # Only declared unordered reference lists; do not reorder upstream values.
    m = deepcopy(message)
    context = m.get("context")
    rows = [m.get("alignment"), m.get("relative_strength")]
    if isinstance(context, dict):
        rows += [context, *context.get("fields", {}).values()]
    for row in rows:
        if isinstance(row, dict):
            for key in ("limitations", "evidence_refs", "field_refs"):
                if refs(row.get(key)):
                    row[key].sort()
    return m


def inspect(message):
    """Preserve raw fixture and opaque core; report local transport diagnostics."""
    raw = deepcopy(message)
    if message.get("artificial") is not True:
        raise ValueError("artificial fixtures only")
    core = deepcopy(message["intrinsic"])
    if type(core.get("cut")) is not int or core["cut"] < 0:
        raise ValueError("fixture requires a nonnegative cut")
    context = message.get("context")
    mode = message.get("mode")
    eligible = (mode == "Full" and isinstance(context, dict)
                and context.get("mode") == "Full" and context.get("provider") == "Capital Rotation PRO"
                and metadata(context) and scope(context, core) and causal(context, core["cut"])
                and present(context.get("universe")) and present(context.get("applicability_ref"))
                and isinstance(context.get("fields"), dict))
    admitted, diagnostics = {}, {}
    for name in FIELDS:
        row = context["fields"].get(name) if eligible else None
        status, reason = field_check(row, core, context) if eligible else (UNKNOWN, "Full context unavailable or incompatible")
        diagnostics[name] = {"status": status, "reason": reason}
        if status == OK:
            admitted[name] = deepcopy(row)
    results = {}
    for kind in ("alignment", "relative_strength"):
        row = message.get(kind)
        status, reason = derived_check(row, core, context if eligible else None, admitted, kind)
        diagnostics[kind] = {"status": status, "reason": reason}
        results[kind] = deepcopy(row) if status == OK else None
    return {"intrinsic": core, "raw": raw, "requested_mode": mode,
            "admitted_mode": "Full" if eligible else None,
            "fields": admitted, **results, "diagnostics": diagnostics,
            "fixture_sha256": sha256_bytes(canonical_json_bytes(_normalized(raw)))}
