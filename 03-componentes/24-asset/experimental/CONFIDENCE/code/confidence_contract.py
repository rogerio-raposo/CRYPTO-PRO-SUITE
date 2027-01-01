"""CP158 artificial claim-confidence representation checks; not a Confidence engine."""
from copy import deepcopy
from replay import canonical_json_bytes, sha256_bytes

OK = "CONSISTENT_SUPPLIED_RECORD"
BAD = "INCONSISTENT_SUPPLIED_RECORD"
UNKNOWN = "UNVERIFIABLE_SUPPLIED_RECORD"
NOT_EVALUATED = "NOT_EVALUATED"
COMPONENTS = {f"C{i}" for i in range(1, 7)}
LEVELS = {f"C{i}": name for i, name in enumerate(
    ("Insufficient", "Low", "Moderate", "High", "Very High"))}
AVAIL = {"AVAILABLE", "UNAVAILABLE", "NOT_EVALUATED", "NOT_APPLICABLE"}
SCOPE = ("asset", "market", "horizon", "source", "island", "operation")
CLASSES = {"Observed", "Derived", "Proxy", "Model-Estimated"}
CONFLICTS = {"CFT-1", "CFT-2", "CFT-3", "CFT-4"}


def _clock(v):
    return type(v) is int and v >= 0


def _scope(s):
    return isinstance(s, dict) and all(isinstance(s.get(k), str) and s[k] for k in SCOPE)


def _unique_list(v):
    return isinstance(v, list) and all(isinstance(x, str) and x for x in v) and len(set(v)) == len(v)


def _canonical(snapshot):
    """Normalize only declared unordered collections, never arbitrary ordered metadata."""
    s = deepcopy(snapshot)
    for collection, key in (("claims", "claim_id"), ("evidence", "evidence_id"), ("conflicts", "conflict_id")):
        for row in s[collection]:
            for field in ("parents", "claim_ids", "evidence_refs", "conflict_refs", "bottlenecks", "limitations"):
                if field in row and _unique_list(row[field]):
                    row[field].sort()
            for field, subkey in (("dependencies", "evidence_id"), ("components", "component_code")):
                if field in row:
                    for item in row[field]:
                        if _unique_list(item.get("evidence_refs")):
                            item["evidence_refs"].sort()
                    row[field].sort(key=lambda x: x[subkey])
            if "independent_pairs" in row:
                row["independent_pairs"] = sorted(sorted(pair) for pair in row["independent_pairs"])
        s[collection].sort(key=lambda x: x[key])
    return s


def _index(rows, field):
    if not isinstance(rows, list):
        raise ValueError("collection must be supplied")
    out = {}
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get(field), str) or not r[field] or r[field] in out:
            raise ValueError("invalid/duplicate identity: " + field)
        out[r[field]] = r
    return out


def _evidence(eid, claim, registry, cut, stack=()):
    """Check declared scope, causality and lineage; not origin authenticity."""
    if eid in stack:
        return BAD, set(), "lineage cycle"
    r = registry.get(eid)
    if r is None:
        return UNKNOWN, set(), "reference absent"
    scope = r.get("scope")
    if r.get("artificial") is not True or not _scope(scope) or not _unique_list(r.get("claim_ids")) or claim["claim_id"] not in r["claim_ids"]:
        return BAD, set(), "evidence binding invalid"
    expected = claim["scope"]
    # Contextual scope is supplied explicitly per claim, never an intrinsic dependency.
    contextual = r.get("role") == "Contextual"
    # A distinct upstream scope can be linked only by explicit contextual permission.
    if scope != expected and (not contextual or scope != claim.get("upstream_scope")):
        return BAD, set(), "incompatible scope"
    if r.get("evidence_class") not in CLASSES or not isinstance(r.get("predicate"), str) or not r["predicate"] or not r.get("revision") or not r.get("provenance"):
        return UNKNOWN, set(), "metadata incomplete"
    t, a, start, end = (r.get(k) for k in ("observed_at", "available_at", "valid_from", "valid_until"))
    if not all(_clock(x) for x in (t, a, start, end)) or not t <= a or not start <= end:
        return BAD, set(), "invalid clocks"
    if a > cut or not start <= cut <= end:
        return UNKNOWN, set(), "not visible or expired"
    if r.get("verified") is not True or r.get("admissible") is not True:
        return UNKNOWN, set(), "verification unavailable"
    parents = r.get("parents")
    if not _unique_list(parents):
        return BAD, set(), "invalid lineage list"
    ancestors = {eid}
    for pid in parents:
        status, lineage, reason = _evidence(pid, claim, registry, cut, stack + (eid,))
        if status != OK:
            return status, set(), reason
        if not contextual and registry[pid].get("role") == "Contextual":
            return BAD, set(), "contextual parent cannot substantiate intrinsic evidence"
        if registry[pid]["available_at"] > a:
            return BAD, set(), "parent not visible at child availability"
        ancestors.update(lineage)
    return OK, ancestors, ""


def _check_claim(c, registry, conflicts, cut, base_scope):
    raw = deepcopy(c)
    reasons, limitations = [], []
    def flag(status, reason):
        reasons.append((status, reason))
    scope = c.get("scope")
    if not _scope(scope) or (scope != base_scope and not (c.get("kind") == "CSM" and scope == c.get("upstream_scope"))):
        flag(BAD, "claim scope mismatch")
        return _result(raw, reasons, limitations)
    if c.get("kind") not in {"Intrinsic", "Scenario", "Setup", "CSM"} or (c.get("kind") == "Setup" and not c.get("setup_id")) or (c.get("kind") == "Scenario" and not c.get("scenario_id")) or not c.get("method_profile"):
        flag(BAD, "claim identity incomplete")
    level, name, availability = c.get("supplied_level"), c.get("level_name"), c.get("confidence_availability")
    if availability not in AVAIL:
        flag(BAD, "confidence availability invalid")
    elif availability == "AVAILABLE":
        if level not in LEVELS or LEVELS.get(level) != name:
            flag(BAD, "ordinal level or label invalid")
    elif level is not None or name is not None or not c.get("confidence_reason"):
        flag(BAD, "absent assessment must be null with reason")
    else:
        flag(UNKNOWN, "confidence not supplied")
    comps = _index(c.get("components", []), "component_code")
    if set(comps) - COMPONENTS:
        flag(BAD, "invalid component code")
    for key in sorted(COMPONENTS):
        comp = comps.get(key)
        if comp is None:
            limitations.append(f"{key}: not supplied")
            continue
        avail = comp.get("availability")
        if avail not in AVAIL or (avail != "AVAILABLE" and (not comp.get("reason") or comp.get("evidence_refs"))):
            flag(BAD, f"{key}: invalid metadata availability")
            continue
        if avail != "AVAILABLE":
            limitations.append(f"{key}: {comp['reason']}")
            continue
        ids = comp.get("evidence_refs")
        if not _unique_list(ids) or not ids:
            limitations.append(f"{key}: no evidence metadata")
            continue
        for rid in ids:
            st, _, reason = _evidence(rid, c, registry, cut)
            if st == BAD:
                flag(BAD, f"{key}: {reason}")
            elif st == UNKNOWN:
                limitations.append(f"{key}: {reason}")
        if key == "C6" and not any(
            registry.get(rid, {}).get("predicate") == "Classification Stability"
            and registry.get(rid, {}).get("validation_scope") == "CLASSIFICATION"
            and _evidence(rid, c, registry, cut)[0] == OK for rid in ids
        ):
            limitations.append("C6: classification stability not supplied (P0 replay is not proof)")
    ids = c.get("evidence_refs")
    if not _unique_list(ids):
        flag(BAD, "invalid evidence list")
        ids = []
    deps = _index(c.get("dependencies", []), "evidence_id")
    if not deps and c.get("classification_kind") == "SUBSTANTIVE":
        flag(UNKNOWN, "claim dependencies not supplied")
    lineage = {}
    for rid in sorted(set(ids) | set(deps)):
        dep = deps.get(rid)
        if dep is not None and type(dep.get("decisive")) is not bool:
            flag(BAD, "dependency decisiveness unspecified")
        st, ancestors, reason = _evidence(rid, c, registry, cut)
        if st == OK and dep and dep.get("predicate") and registry[rid].get("predicate") != dep["predicate"]:
            st, reason = BAD, "predicate incompatible with declared dependency"
        if st == OK and dep and dep.get("evidence_class") and registry[rid].get("evidence_class") != dep["evidence_class"]:
            st, reason = BAD, "evidence class incompatible with declared dependency"
        if st == OK and dep and dep.get("decisive") is True and c["kind"] != "CSM" and registry[rid].get("role") == "Contextual":
            st, reason = UNKNOWN, "contextual evidence cannot prove intrinsic dependency"
        if st == OK:
            lineage[rid] = ancestors
        elif st == BAD:
            flag(BAD, rid + ": " + reason)
        elif dep and dep.get("decisive") is True:
            flag(UNKNOWN, rid + ": " + reason)
        else:
            limitations.append(rid + ": optional or undeclared evidence unavailable: " + reason)
    for pair in c.get("independent_pairs", []):
        if not _unique_list(pair) or len(pair) != 2 or any(rid not in ids for rid in pair):
            flag(BAD, "independence assertion malformed")
        elif all(rid in lineage for rid in pair) and lineage[pair[0]] & lineage[pair[1]]:
            flag(BAD, "shared lineage contradicts supplied independence")
        else:
            limitations.append("independence supplied, not authenticated: " + "/".join(sorted(pair)))
    attached = c.get("conflict_refs")
    if not _unique_list(attached):
        flag(BAD, "invalid conflict refs")
        attached = []
    targeted = {k for k, v in conflicts.items() if c["claim_id"] in v.get("claim_ids", [])}
    if targeted - set(attached):
        flag(UNKNOWN, "targeted conflict reference omitted")
    for cid in sorted(set(attached) | targeted):
        x = conflicts.get(cid)
        if x is None:
            flag(UNKNOWN, "conflict reference absent")
            continue
        if x.get("type") not in CONFLICTS or c["claim_id"] not in x.get("claim_ids", []) or type(x.get("decisive")) is not bool or type(x.get("resolved")) is not bool:
            flag(BAD, "conflict binding malformed")
            continue
        xrefs = x.get("evidence_refs")
        if not _unique_list(xrefs) or not xrefs:
            flag(UNKNOWN, "conflict proof absent")
        else:
            for rid in xrefs:
                st, _, reason = _evidence(rid, c, registry, cut)
                if st != OK:
                    flag(st, "conflict: " + reason)
        # Do not adjudicate resolution; require explicit visible reference for supplied resolution.
        if x["resolved"]:
            st, _, reason = _evidence(x.get("resolution_ref"), c, registry, cut)
            if st != OK:
                flag(st, "resolution: " + reason)
        elif x["decisive"] and x["type"] in {"CFT-2", "CFT-3", "CFT-4"}:
            flag(UNKNOWN, "supplied decisive unresolved conflict")
    if c.get("local_sufficiency") == "INSUFFICIENT":
        flag(UNKNOWN, "local insufficiency")
    if c.get("local_sufficiency") not in {"SUFFICIENT", "DEGRADED", "INSUFFICIENT", "NOT_APPLICABLE"}:
        flag(UNKNOWN, "local sufficiency not supplied")
    if c.get("classification_kind") not in {"SUBSTANTIVE", "EPISTEMIC", "ABSENT"}:
        flag(BAD, "classification kind invalid")
    if c.get("classification_kind") == "ABSENT" or c.get("classification_availability") != "AVAILABLE":
        flag(UNKNOWN, "classification unavailable")
    if c.get("classification_kind") == "SUBSTANTIVE" and (
        c.get("supplied_value") is None or c.get("supplied_value") == "Indeterminate"
    ):
        flag(BAD, "invalid substantive value")
    if c.get("classification_kind") == "EPISTEMIC" and c.get("supplied_value") != "Indeterminate":
        flag(BAD, "unsupported epistemic value")
    if c.get("prior_disposition") != "ADMITTED":
        flag(UNKNOWN, "prior classification not admitted")
    if c.get("hard_gate_failed") is True:
        flag(UNKNOWN, "prior hard gate failed")
    if level == "C0" and c.get("classification_kind") == "SUBSTANTIVE":
        flag(UNKNOWN, "explicit C0 prevents substantive conclusion")
    return _result(raw, reasons, limitations)


def _result(raw, reasons, limitations):
    statuses = {s for s, _ in reasons}
    diagnostic = BAD if BAD in statuses else UNKNOWN if UNKNOWN in statuses else OK
    # An existing explicit epistemic assessment is not a fabricated substantive value.
    admit = diagnostic == OK and raw.get("classification_kind") == "SUBSTANTIVE"
    retain_epistemic = diagnostic != BAD and raw.get("classification_kind") == "EPISTEMIC" and raw.get("supplied_value") == "Indeterminate" and raw.get("classification_availability") == "AVAILABLE"
    return {"supplied_claim": raw, "diagnostic": diagnostic,
            "admitted_supplied_value": raw.get("supplied_value") if admit or retain_epistemic else None,
            "reasons": sorted({r for _, r in reasons}), "limitations": sorted(set(limitations))}


def validate_snapshot(snapshot):
    """Artificial consistency only, not a score, global gate or production output."""
    if snapshot.get("artificial") is not True or not _scope(snapshot.get("scope")) or not _clock(snapshot.get("cut")):
        raise ValueError("explicit artificial scope and cut required")
    claims = _index(snapshot.get("claims"), "claim_id")
    registry = _index(snapshot.get("evidence"), "evidence_id")
    conflicts = _index(snapshot.get("conflicts"), "conflict_id")
    normalized = _canonical(snapshot)
    results = [_check_claim(c, registry, conflicts, snapshot["cut"], snapshot["scope"]) for c in normalized["claims"]]
    return {"artificial": True, "claim_results": results,
            "supplied_snapshot_sha256": sha256_bytes(canonical_json_bytes(normalized))}
