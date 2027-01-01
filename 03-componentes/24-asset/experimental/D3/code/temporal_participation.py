"""CP144 candidate; isolated finalized-observation consumer, not formal P3.

The caller supplies P0-admissible normalized records and provenance; this
does not replace P0 validation, acquisition, or the canonical market policy.
"""
from dataclasses import dataclass, asdict, replace
from decimal import Decimal, InvalidOperation
from fractions import Fraction

SCHEMA = "D3-TP-CANDIDATE-1"
DURATIONS = {"1h": 3_600_000_000, "4h": 14_400_000_000, "1d": 86_400_000_000}


class InputError(ValueError):
    pass


@dataclass(frozen=True)
class Identity:
    instrument: str
    venue: str
    market: str
    base: str
    quote: str
    timeframe: str
    source: str
    source_segment: str
    dataset: str
    data_version: str
    field: str
    unit: str

    def __post_init__(self):
        if any(type(v) is not str or not v.strip() or v != v.strip()
               for v in asdict(self).values()):
            raise InputError("Ambiguous identity")
        if self.timeframe not in DURATIONS:
            raise InputError("Unsupported candidate timeframe")
        if (self.field, self.unit) not in (
                ("quote_volume", self.quote), ("volume", self.base)):
            raise InputError("Invalid selected field/unit")


@dataclass(frozen=True)
class Profile:
    window: int
    experiment: str
    method: str
    code: str
    parameter: str

    def __post_init__(self):
        if type(self.window) is not int or self.window < 3:
            raise InputError("W must be integer >= 3")
        if any(type(v) is not str or not v.strip()
               for k, v in asdict(self).items() if k != "window"):
            raise InputError("Missing profile provenance")


def exact_value(raw):
    if type(raw) not in (int, str, Decimal):
        raise InputError("Not an exact decimal")
    try:
        d = Decimal(raw)
        if not d.is_finite() or d < 0:
            raise InputError("Nonfinite or negative volume")
        return Fraction(d)
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise InputError("Invalid volume") from exc


def decimal_string(x):
    # Fractions from finite decimals and their midpoints terminate exactly.
    d = x.denominator
    a = b = 0
    while d % 2 == 0:
        d //= 2
        a += 1
    while d % 5 == 0:
        d //= 5
        b += 1
    if d != 1:
        raise InputError("Nonterminating exact decimal")
    places = max(a, b)
    n = x.numerator * 2 ** (places - a) * 5 ** (places - b)
    if not places:
        return str(n)
    digits = str(n).zfill(places + 1)
    return (digits[:-places] + "." + digits[-places:]).rstrip("0").rstrip(".")


def ratio_string(x):
    n, remainder = divmod(x.numerator * 10**12, x.denominator)
    if 2 * remainder > x.denominator or (2 * remainder == x.denominator and n % 2):
        n += 1
    whole, frac = divmod(n, 10**12)
    return f"{whole}.{frac:012d}"


def median(values):
    ordered = sorted(values)
    i = len(ordered) // 2
    return ordered[i] if len(ordered) % 2 else (ordered[i-1] + ordered[i]) / 2


@dataclass(frozen=True)
class State:
    profile: Profile
    identity: Identity | None = None
    island: str | None = None
    segment: int = 0
    last_end: int | None = None
    last_detection: int | None = None
    history: tuple = ()  # (open, end, canonical volume)
    reset_causes: tuple = ()
    last_provenance: tuple = ()  # (origin, evidence reference, quality, flags)

    def snapshot(self):
        return {"schema": SCHEMA, **asdict(self)}

    @classmethod
    def restore(cls, snapshot, profile, identity):
        if snapshot.get("schema") != SCHEMA or snapshot.get("profile") != asdict(profile):
            raise InputError("Snapshot profile/schema mismatch")
        if snapshot.get("identity") != (asdict(identity) if identity else None):
            raise InputError("Snapshot identity mismatch")
        s = cls(profile=profile, identity=identity, island=snapshot["island"],
                segment=snapshot["segment"], last_end=snapshot["last_end"],
                last_detection=snapshot["last_detection"],
                history=tuple(tuple(x) for x in snapshot["history"]),
                reset_causes=tuple(snapshot["reset_causes"]),
                last_provenance=tuple(snapshot["last_provenance"][:3]) +
                    (tuple(snapshot["last_provenance"][3]),) if snapshot["last_provenance"] else ())
        if len(s.history) > profile.window:
            raise InputError("Oversized history")
        if s.identity is None:
            if s != cls(profile):
                raise InputError("Invalid empty snapshot")
        else:
            dur = DURATIONS[s.identity.timeframe]
            if (type(s.segment) is not int or s.segment < 1 or
                type(s.last_end) is not int or s.last_end <= 0 or s.last_end % dur or
                type(s.last_detection) is not int or s.last_detection < s.last_end or
                not isinstance(s.island, str) or not s.island.strip()):
                raise InputError("Invalid snapshot boundary")
            if (len(s.last_provenance) != 4 or
                any(type(x) is not str or not x.strip() for x in s.last_provenance[:3]) or
                s.last_provenance[2] not in ("RELIABLE", "UNRELIABLE") or
                any(type(x) is not str or not x.strip() for x in s.last_provenance[3])):
                raise InputError("Missing snapshot provenance")
            previous = None
            for start, end, value in s.history:
                if (type(start) is not int or type(end) is not int or start < 0 or
                    start % dur or end-start != dur or
                    (previous is not None and start != previous) or
                    decimal_string(exact_value(value)) != value):
                    raise InputError("Invalid snapshot history")
                previous = end
            if previous is not None and previous != s.last_end:
                raise InputError("Snapshot history not at last observation")
        return s


def consume(state, record, identity, replay_timestamp):
    """Return (new state, finalized result or None). No I/O or mutable state.
    Each consumer is an isolated chronological lane; parallel lanes are separate.
    Explicit identity changes reset; P0 must reject invalid upstream OHLC first.
    """
    if not isinstance(identity, Identity):
        raise InputError("Required identity")
    start, end = record.get("open_time_us"), record.get("interval_end_us")
    dur = DURATIONS[identity.timeframe]
    if (type(start) is not int or type(end) is not int or start < 0 or
            start % dur or end-start != dur or type(replay_timestamp) is not int or
            replay_timestamp < 0):
        raise InputError("Invalid/misaligned timestamp")
    if record.get("instrument") != identity.instrument or record.get("timeframe") != identity.timeframe:
        raise InputError("Record identity mismatch")
    island = record.get("analysis_island_id")
    if not isinstance(island, str) or not island.strip():
        raise InputError("Missing island identity")
    if type(record.get("complete")) is not bool:
        raise InputError("Missing completeness")
    if not record["complete"] or end > replay_timestamp:
        return state, None
    if record.get("p0_admissible") is not True:
        raise InputError("P0 admissibility required")
    if state.last_end is not None and (start < state.last_end or replay_timestamp < state.last_detection):
        raise InputError("Duplicate, overlapping or out-of-order record")
    flags = record.get("quality_flags", [])
    if not isinstance(flags, (tuple, list)) or any(type(f) is not str or not f.strip() for f in flags):
        raise InputError("Invalid quality flags")
    quality = record.get("volume_quality")
    if quality not in ("RELIABLE", "UNRELIABLE"):
        raise InputError("Missing selected-volume quality")
    if type(record.get("explicit_gap", False)) is not bool:
        raise InputError("Invalid gap flag")
    origin, evidence = record.get("data_origin"), record.get("evidence_ref")
    if any(type(x) is not str or not x.strip() for x in (origin, evidence)):
        raise InputError("Missing provenance")
    causes = []
    if state.identity is None:
        causes.append("INITIAL")
        if record.get("explicit_gap", False):
            causes.append("GAP")
    else:
        if state.identity != identity:
            causes.append("IDENTITY")
        if state.island != island:
            causes.append("ISLAND")
        if start != state.last_end or record.get("explicit_gap", False):
            causes.append("GAP")
    history = () if causes else state.history
    raw = record.get(identity.field)
    v = None
    if raw is None:
        reason = "MISSING_VOLUME"
    else:
        try:
            v = exact_value(raw)
            reason = None
        except InputError:
            reason = "INVALID_VOLUME"
    if quality == "UNRELIABLE" and reason is None:
        reason = "UNRELIABLE_VOLUME"
        v = None
    count = len(history)
    baseline = ratio = relation = None
    if reason:
        causes.append(reason)
        history = ()
    else:
        if count < state.profile.window:
            reason = "WARMUP"
        else:
            b = median([exact_value(x[2]) for x in history])
            baseline = decimal_string(b)
            if b == 0:
                reason = "ZERO_BASELINE"
            else:
                reason = "OK"
                ratio = ratio_string(v / b)
                relation = "BELOW" if v < b else "ABOVE" if v > b else "EQUAL"
        history = (*history, (start, end, decimal_string(v)))[-state.profile.window:]
    segment = state.segment + bool(causes)
    result = {
        "schema": SCHEMA, "identity": asdict(identity), "profile": asdict(state.profile),
        "open_time_us": start, "interval_end_us": end, "replay_timestamp_us": replay_timestamp,
        "island": island, "segment": segment, "prior_count": count,
        "baseline_method": "MEDIAN", "baseline": baseline,
        "current": decimal_string(v) if v is not None else None,
        "ratio": ratio, "relation": relation, "reason": reason,
        "reset_causes": list(causes), "quality_flags": sorted(set(flags)),
        "volume_quality": quality, "p0_admissible": True,
        "data_origin": origin,
        "evidence_ref": evidence,
    }
    return replace(state, identity=identity, island=island, segment=segment,
                   last_end=end, last_detection=replay_timestamp, history=history,
                   reset_causes=tuple(causes) if causes else state.reset_causes,
                   last_provenance=(origin, evidence, quality, tuple(sorted(set(flags))))), result
