"""CP156 artificial record consistency, not a setup detector or state engine."""
from copy import deepcopy
from replay import canonical_json_bytes, sha256_bytes

OK, BAD, UNKNOWN, OUT = "CONSISTENT", "INCONSISTENT", "UNVERIFIABLE", "OUT_OF_SCOPE"
STATES = {"Watch", "Developing", "Confirmed", "Extended", "Lapsed", "Invalidated", "Resolved"}
TERMINAL = {"Lapsed", "Invalidated", "Resolved"}
GATES = {
    "F1": ("Trend Integrity Preserved", "Valid Continuation Location", "Directional Resumption"),
    "F2": ("Valid Structure", "PCSB", "Acceptance Outside Structure"),
    "F3": ("Prior Structure Lost", "Transition Resolved", "Opposite Structure Established"),
    "F4": ("Range Remains Valid", "Relevant Extreme Interaction", "Rejection or Re-Acceptance Inside Range"),
}
D3 = {"Acceptance Outside Structure", "Rejection or Re-Acceptance Inside Range"}
IDENTITY = ("setup_id", "family", "direction", "horizon", "asset", "market", "island",
            "origin_scenario_id", "premise_ref", "confirmation_spec_ref",
            "invalidation_spec_ref", "validity_rule_ref", "resolution_rule_ref", "method_version")
SCOPE = ("asset", "market", "island", "horizon")
REFS = IDENTITY[8:13]


def _diag(status, reason, supplied=None):
    return {"diagnostic": status, "reason": reason, "supplied_record": deepcopy(supplied)}


def _clock(x):
    return type(x) is int and x >= 0


def _identity(i):
    return isinstance(i, dict) and all(isinstance(i.get(k), str) and i[k] for k in IDENTITY) and i["family"] in GATES


def _ref_status(refs, rid, identity, cut):
    if not isinstance(rid, str) or rid not in refs:
        return UNKNOWN
    r = refs[rid]
    if r.get("artificial") is not True or any(r.get(k) != identity[k] for k in SCOPE):
        return BAD
    if identity["setup_id"] not in r.get("setup_ids", []) or identity["origin_scenario_id"] not in r.get("scenario_ids", []):
        return BAD
    t, a = r.get("event_time"), r.get("available_at")
    if not _clock(t) or not _clock(a) or t > a:
        return BAD
    return OK if a <= cut else UNKNOWN


def _refs_status(refs, ids, identity, cut):
    if not isinstance(ids, (list, tuple)) or not ids:
        return UNKNOWN
    statuses = [_ref_status(refs, r, identity, cut) for r in ids]
    return BAD if BAD in statuses else UNKNOWN if UNKNOWN in statuses else OK


def compare_identities(previous, supplied):
    """Check immutable supplied identity only; never allocate IDs or choose competitors."""
    if not _identity(previous) or not _identity(supplied):
        return _diag(UNKNOWN, "identity incomplete")
    if previous["setup_id"] == supplied["setup_id"] and any(previous[k] != supplied[k] for k in IDENTITY):
        return _diag(BAD, "immutable identity mismatch")
    return _diag(OK, "identity preserved or distinct supplied ID")


def _confirmation(i, e, refs):
    c = e.get("confirmation")
    if not isinstance(c, dict):
        return UNKNOWN, "confirmation record absent"
    t = e["event_time"]
    w = c.get("window")
    if not isinstance(w, list) or len(w) != 2 or not all(_clock(x) for x in w):
        return UNKNOWN, "confirmation window absent"
    if not w[0] <= t <= w[1] or w[1] > e["available_at"] or c.get("confirmation_event") != t:
        return BAD, "window/event mismatch"
    for k in ("invalidation", "lapse", "critical_ambiguity"):
        if c.get(k) is True:
            return (UNKNOWN if k == "critical_ambiguity" else BAD), "confirmation prerequisite affected"
        if c.get(k) is not False:
            return UNKNOWN, "confirmation prerequisite not supplied"
    gates = c.get("gates")
    if not isinstance(gates, dict):
        return UNKNOWN, "gate records absent"
    starts = []
    for name in GATES[i["family"]]:
        g = gates.get(name)
        if not isinstance(g, dict):
            return UNKNOWN, "required gate absent"
        state = g.get("state")
        if state not in {"SATISFIED", "NOT SATISFIED", "INDETERMINATE"}:
            return UNKNOWN, "invalid or absent gate state"
        if g.get("verified") is not True or g.get("decisive_degradation") is not False or state == "INDETERMINATE":
            return UNKNOWN, "required gate unverifiable"
        result = _refs_status(refs, g.get("evidence_refs"), i, t)
        if result != OK:
            return result, "gate evidence unavailable or incompatible"
        required_dimensions = {"D3"} if name in D3 else {"D1", "D2", "D3", "D4", "D5"}
        # A supplied intrinsic predicate must be linked explicitly. A CSM/Confidence
        # reference or merely a generic Breach cannot attest to a mandatory gate.
        if not any(refs[r].get("dimension") in required_dimensions and refs[r].get("predicate") == name for r in g["evidence_refs"]):
            return UNKNOWN, "specific intrinsic gate evidence absent"
        if state == "NOT SATISFIED":
            return BAD, "verified negative gate"
        start, end = g.get("valid_from"), g.get("valid_until")
        if not _clock(start) or not _clock(end):
            return UNKNOWN, "gate interval absent"
        if not start <= t <= end:
            return BAD, "gates not simultaneously valid"
        starts.append(start)
    if max(starts) != t:
        return BAD, "supplied event not first simultaneous instant in supplied intervals"
    return OK, "supplied confirmation consistent, not generated"


def _transition(i, e, refs, prior_confirmed):
    a, b = e.get("from_state"), e.get("to_state")
    if a in TERMINAL:
        return BAD, "terminal cannot continue"
    if b == "Lapsed" and a not in {"Watch", "Developing"}:
        return BAD, "lapse is pre-confirmation"
    if b == "Resolved" and not prior_confirmed:
        return BAD, "resolution requires prior confirmation"
    if a == "Extended" and b in {"Watch", "Developing", "Confirmed"}:
        return BAD, "extended irreversible"
    if b == "Confirmed":
        if a != "Developing":
            return OUT, "confirmation pair outside focused contract"
        return _confirmation(i, e, refs)
    if (a, b) == ("Watch", "Developing"):
        return OK, "supplied development record"
    requirement = None
    if b == "Extended" and a == "Confirmed":
        requirement = ("thesis_valid", "timing_deteriorated")
    elif b == "Lapsed" and a in {"Watch", "Developing"}:
        requirement = ("relevance_lost", "no_falsification")
    elif b == "Resolved" and a in {"Confirmed", "Extended"} and prior_confirmed:
        requirement = ("technical_function_fulfilled",)
    elif b == "Invalidated" and a in STATES - TERMINAL:
        requirement = ("premise_falsified",)
    if requirement:
        facts = e.get("reason_facts")
        if not isinstance(facts, dict):
            return UNKNOWN, "supplied reason missing"
        if any(facts.get(k) is False for k in requirement):
            return BAD, "supplied reason contradicts transition"
        if not all(facts.get(k) is True for k in requirement):
            return UNKNOWN, "supplied reason incomplete"
        return OK, "supplied transition consistent"
    return OUT, "transition not specified in focused contract"


def validate_snapshot(snapshot, events, refs):
    """Validate an explicitly supplied artificial snapshot and its visible antecedents.

    events must be the history declared for this cut, not a full future ledger.
    Returns diagnostics only; does not select a setup, synthesize events or emit states.
    """
    if not isinstance(snapshot, dict) or snapshot.get("artificial") is not True:
        return _diag(BAD, "artificial fixture required")
    if snapshot.get("object_absent") is True:
        if snapshot.get("identity") is not None or snapshot.get("state") is not None or events:
            return _diag(BAD, "No Setup is not an object or state")
        return _diag(OK, "explicit supplied absence", snapshot)
    i, cut, state = snapshot.get("identity"), snapshot.get("cut"), snapshot.get("state")
    if not _identity(i) or not _clock(cut):
        return _diag(UNKNOWN, "identity or cut incomplete")
    if state not in STATES:
        return _diag(BAD, "not a lifecycle label")
    if not isinstance(refs, dict) or not isinstance(events, list) or not events:
        return _diag(UNKNOWN, "history or references missing")
    status = _refs_status(refs, [i[k] for k in REFS], i, cut)
    if status != OK:
        return _diag(status, "identity references unavailable or incompatible")
    status = _refs_status(refs, snapshot.get("evidence_refs"), i, cut)
    if status != OK:
        return _diag(status, "snapshot evidence unavailable or incompatible")
    indexed = {}
    for e in events:
        if not isinstance(e, dict):
            return _diag(BAD, "event envelope malformed")
        eid = e.get("event_id")
        if not isinstance(eid, str) or not eid or eid in indexed:
            return _diag(BAD, "duplicate or absent event ID")
        if e.get("artificial") is not True or e.get("setup_id") != i["setup_id"] or e.get("method_version") != i["method_version"] or any(e.get(k) != i[k] for k in SCOPE):
            return _diag(BAD, "event identity or scope mismatch")
        t, a, oc = e.get("event_time"), e.get("available_at"), e.get("observation_cut")
        if not all(_clock(x) for x in (t, a, oc)) or not t <= a <= oc:
            return _diag(BAD, "invalid clocks")
        if oc > cut:
            return _diag(UNKNOWN, "future event not visible")
        if e.get("to_state") not in STATES:
            return _diag(BAD, "invalid event state")
        indexed[eid] = e
    # Follow explicit predecessor links, not input order or lexical tie breaking.
    roots = [e for e in events if e.get("previous_event_id") is None]
    if len(roots) != 1:
        return _diag(UNKNOWN, "missing or ambiguous origin")
    children = {}
    for e in events:
        parent = e.get("previous_event_id")
        if parent is not None:
            if parent not in indexed:
                return _diag(UNKNOWN, "missing predecessor")
            if parent in children:
                return _diag(UNKNOWN, "ambiguous branch")
            children[parent] = e
    root = roots[0]
    if root.get("from_state") is not None or root["to_state"] not in {"Watch", "Developing"}:
        return _diag(OUT, "initial state needs separately supplied antecedents")
    ordered, seen = [], set()
    event = root
    prior = None
    prior_confirmed = False
    while event is not None:
        eid = event["event_id"]
        if eid in seen:
            return _diag(BAD, "cyclic history")
        seen.add(eid)
        ids = event.get("evidence_refs")
        if not isinstance(ids, list) or not ids:
            return _diag(UNKNOWN, "event evidence absent")
        status = _refs_status(refs, ids + [event.get("reason_ref")], i, event["event_time"])
        if status != OK:
            return _diag(status, "event proof unavailable or incompatible")
        if prior is not None:
            if event["event_time"] <= prior["event_time"]:
                return _diag(UNKNOWN if event["event_time"] == prior["event_time"] else BAD, "event chronology inconsistent or ambiguous")
            if prior["available_at"] > event["event_time"] or prior["observation_cut"] > event["observation_cut"]:
                return _diag(UNKNOWN, "predecessor not causally visible")
            if event.get("from_state") != prior["to_state"]:
                return _diag(BAD, "from-state contradicts predecessor")
            status, reason = _transition(i, event, refs, prior_confirmed)
            if status != OK:
                return _diag(status, reason)
            prior_confirmed |= event["to_state"] == "Confirmed"
        ordered.append(deepcopy(event))
        prior = event
        event = children.get(eid)
    if len(seen) != len(events):
        return _diag(BAD, "disconnected history")
    if snapshot.get("last_event_id") != prior["event_id"] or state != prior["to_state"]:
        return _diag(BAD, "snapshot contradicts supplied log")
    supplied = {"snapshot": deepcopy(snapshot), "events": ordered}
    result = _diag(OK, "supplied artificial record consistent; no state generated", supplied)
    result["sha256"] = sha256_bytes(canonical_json_bytes(supplied))
    return result


def compare_history(earlier_snapshot, earlier_events, later_snapshot, later_events, refs):
    """Compare two supplied cuts; never reconstruct a missing earlier snapshot."""
    a = validate_snapshot(earlier_snapshot, earlier_events, refs)
    b = validate_snapshot(later_snapshot, later_events, refs)
    if a["diagnostic"] != OK or b["diagnostic"] != OK:
        return _diag(UNKNOWN, "one supplied history is not consistent")
    if earlier_snapshot.get("object_absent") or later_snapshot.get("object_absent"):
        return _diag(OUT, "absence not a lifecycle history")
    i, j = earlier_snapshot["identity"], later_snapshot["identity"]
    if i["setup_id"] != j["setup_id"] or compare_identities(i, j)["diagnostic"] != OK:
        return _diag(BAD, "history identity changed")
    if earlier_snapshot["cut"] > later_snapshot["cut"]:
        return _diag(BAD, "cuts reversed")
    old = a["supplied_record"]["events"]
    later = b["supplied_record"]["events"]
    # At the earlier cut no new records may become retrospectively visible.
    visible = [e for e in later if e["observation_cut"] <= earlier_snapshot["cut"]]
    if visible != old or later[:len(old)] != old:
        return _diag(BAD, "prior history changed")
    return {"diagnostic": OK, "reason": "earlier supplied history preserved", "earlier_sha256": a["sha256"]}
