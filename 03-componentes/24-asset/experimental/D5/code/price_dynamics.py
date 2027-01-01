"""CP146 isolated price-dynamics candidate. No D1/D3 or market I/O.
P0 replay is external; use its original canonical serializer for checkpoints.
"""
from dataclasses import dataclass, asdict, replace
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import re

from replay import canonical_json_bytes, sha256_bytes

SCHEMA = "D5-PRICE-DYNAMICS-CANDIDATE-1"
DURATIONS = {"1h": 3_600_000_000, "4h": 14_400_000_000, "1d": 86_400_000_000}


class InputError(ValueError):
    pass


def nonblank(v):
    return type(v) is str and bool(v.strip()) and v == v.strip()


@dataclass(frozen=True)
class Identity:
    instrument: str
    venue: str
    market: str
    base: str
    quote: str
    price_unit: str
    timeframe: str
    source: str
    source_segment: str
    dataset: str
    data_version: str

    def __post_init__(self):
        if not all(nonblank(v) for v in asdict(self).values()):
            raise InputError("Missing/ambiguous series identity")
        if self.timeframe not in DURATIONS or self.price_unit != self.quote + "/" + self.base:
            raise InputError("Unsupported timeframe or price unit")


@dataclass(frozen=True)
class Profile:
    n: int
    w: int
    experiment: str
    method: str
    code: str
    parameter: str

    def __post_init__(self):
        if type(self.n) is not int or self.n < 2 or type(self.w) is not int or self.w < 3:
            raise InputError("N >= 2, W >= 3 required")
        if not all(nonblank(v) for k, v in asdict(self).items() if k not in ("n","w")):
            raise InputError("Missing profile identity")


def exact(raw):
    if type(raw) not in (int, str, Decimal):
        raise InputError("Exact decimal required")
    if type(raw) is str and re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", raw) is None:
        raise InputError("Malformed decimal")
    try:
        d = Decimal(raw)
        if not d.is_finite():
            raise InputError("Nonfinite input")
        return Fraction(d)
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise InputError("Invalid decimal") from exc


def decimal_string(x):
    """Exact terminating signed decimal, independent of Decimal context."""
    x = Fraction(x)
    sign = "-" if x < 0 else ""
    d = x.denominator
    a = b = 0
    while d % 2 == 0:
        d //= 2
        a += 1
    while d % 5 == 0:
        d //= 5
        b += 1
    if d != 1:
        raise InputError("Nonterminating raw decimal")
    places = max(a, b)
    n = abs(x.numerator) * 2 ** (places-a) * 5 ** (places-b)
    if not places:
        return sign + str(n)
    digits = str(n).zfill(places+1)
    return sign + (digits[:-places] + "." + digits[-places:]).rstrip("0").rstrip(".")


def ratio_string(x):
    """Round exact rational 12 fractional places, half-even, no negative zero."""
    x = Fraction(x)
    n, r = divmod(abs(x.numerator)*10**12, x.denominator)
    if 2*r > x.denominator or (2*r == x.denominator and n % 2):
        n += 1
    whole, frac = divmod(n, 10**12)
    return ("-" if x < 0 and n else "") + f"{whole}.{frac:012d}"


def median(values):
    v = sorted(values)
    i = len(v)//2
    return v[i] if len(v)%2 else (v[i-1]+v[i])/2


@dataclass(frozen=True)
class Bar:
    start: int
    end: int
    detection: int
    o: str
    h: str
    l: str
    c: str
    origin: str
    evidence: str
    flags: tuple[str, ...]

    def __post_init__(self):
        if (type(self.start) is not int or type(self.end) is not int or
                type(self.detection) is not int or not 0 <= self.start < self.end <= self.detection):
            raise InputError("Invalid candle chronology")
        prices = [exact(x) for x in (self.o,self.h,self.l,self.c)]
        o,h,l,c = prices
        if min(prices) <= 0 or h < max(o,c) or l > min(o,c) or h < l:
            raise InputError("Invalid OHLC")
        if tuple(decimal_string(x) for x in prices) != (self.o,self.h,self.l,self.c):
            raise InputError("Noncanonical stored price")
        if not nonblank(self.origin) or not nonblank(self.evidence):
            raise InputError("Missing provenance")
        if type(self.flags) is not tuple or any(not nonblank(x) for x in self.flags):
            raise InputError("Invalid flags")
        if self.flags != tuple(sorted(set(self.flags))):
            raise InputError("Noncanonical flags")


def true_range(bar, prev):
    prior = exact(prev.c)
    h,l = exact(bar.h),exact(bar.l)
    return max(h-l, abs(h-prior), abs(l-prior))


@dataclass(frozen=True)
class State:
    profile: Profile
    identity: Identity | None = None
    island: str | None = None
    segment: int = 0
    contiguous_count: int = 0
    history: tuple[Bar, ...] = ()
    last_reset: tuple[str, ...] = ()

    def snapshot(self):
        return {"schema": SCHEMA, **asdict(self)}

    @classmethod
    def restore(cls, value, profile, identity):
        try:
            if value["schema"] != SCHEMA or value["profile"] != asdict(profile):
                raise InputError("Snapshot profile/schema mismatch")
            if value["identity"] != (asdict(identity) if identity else None):
                raise InputError("Snapshot identity mismatch")
            bars = tuple(Bar(**(b | {"flags":tuple(b["flags"])})) for b in value["history"])
            s = cls(profile,identity,value["island"],value["segment"],
                    value["contiguous_count"],bars,tuple(value["last_reset"]))
            if identity is None:
                if s != cls(profile):
                    raise InputError("Invalid empty state")
                return s
            if (not nonblank(s.island) or type(s.segment) is not int or s.segment < 1 or
                type(s.contiguous_count) is not int or s.contiguous_count < 1 or
                len(bars) != min(s.contiguous_count,profile.n+profile.w+1) or
                not s.last_reset or any(x not in ("INITIAL","IDENTITY","ISLAND","GAP") for x in s.last_reset)):
                raise InputError("Invalid snapshot lane")
            dur = DURATIONS[identity.timeframe]
            for j,b in enumerate(bars):
                if b.start % dur or b.end-b.start != dur or (j and
                    (b.start != bars[j-1].end or b.detection < bars[j-1].detection)):
                    raise InputError("Invalid snapshot chronology")
            return s
        except (KeyError, TypeError, ValueError) as exc:
            raise InputError("Invalid snapshot: " + str(exc)) from exc


def consume(state, record, identity, replay_timestamp):
    """Pure one-lane operation. Upstream P0 admission required; no correction."""
    if not isinstance(identity,Identity):
        raise InputError("Missing identity")
    start,end = record.get("open_time_us"),record.get("interval_end_us")
    dur=DURATIONS[identity.timeframe]
    if (type(start) is not int or type(end) is not int or start < 0 or
        start % dur or end-start != dur or type(replay_timestamp) is not int or replay_timestamp < 0):
        raise InputError("Invalid/misaligned timestamp")
    if record.get("instrument") != identity.instrument or record.get("timeframe") != identity.timeframe:
        raise InputError("Record identity mismatch")
    island=record.get("analysis_island_id")
    if not nonblank(island) or type(record.get("complete")) is not bool:
        raise InputError("Missing island/completeness")
    if not record["complete"] or end > replay_timestamp:
        return state,None
    if record.get("p0_admissible") is not True:
        raise InputError("P0 admissibility required")
    prev=state.history[-1] if state.history else None
    if prev and (start < prev.end or replay_timestamp < prev.detection):
        raise InputError("Duplicate, overlap or nonmonotonic finalized input")
    flags=record.get("quality_flags")
    if not isinstance(flags,(list,tuple)) or any(not nonblank(x) for x in flags):
        raise InputError("Missing/invalid quality flags")
    gap=record.get("explicit_gap",False)
    if type(gap) is not bool:
        raise InputError("Invalid gap flag")
    vals=tuple(decimal_string(exact(record.get(k))) for k in ("open","high","low","close"))
    bar=Bar(start,end,replay_timestamp,*vals,record.get("data_origin"),
            record.get("evidence_ref"),tuple(sorted(set(flags))))
    causes=[]
    if prev is None:
        causes.append("INITIAL")
    else:
        if state.identity != identity:
            causes.append("IDENTITY")
        if state.island != island:
            causes.append("ISLAND")
    if gap or (prev and start != prev.end):
        causes.append("GAP")
    history=() if causes else state.history
    n,w=state.profile.n,state.profile.w
    history=(*history,bar)[-(n+w+1):]
    count=1 if causes else state.contiguous_count+1
    tr=true_range(bar,history[-2]) if len(history)>1 else None
    result={
        "schema":SCHEMA,"identity":asdict(identity),"profile":asdict(state.profile),
        "open_time_us":start,"interval_end_us":end,"replay_timestamp_us":replay_timestamp,
        "island":island,"segment":state.segment+bool(causes),"contiguous_count":count,
        "reset_causes":causes,"data_origin":bar.origin,"evidence_ref":bar.evidence,
        "quality_flags":list(bar.flags),"p0_admissible":True,
        "anchor_end_us":None,"anchor_close":None,"current_close":bar.c,
        "displacement":None,"magnitude":None,"return":None,"rate":None,"direction":None,
        "tr":decimal_string(tr) if tr is not None else None,"baseline":None,
        "tr_predecessor_evidence":history[-2].evidence if len(history)>1 else None,
        "tr_predecessor_end_us":history[-2].end if len(history)>1 else None,
        "baseline_fraction":None,"impulse":None,"path":None,"efficiency":None,
        "movement_reason":"MOVEMENT_WARMUP","tr_reason":"OK" if tr is not None else "TR_NO_PREV_CLOSE",
        "baseline_reason":"BASELINE_WARMUP","impulse_reason":"BASELINE_WARMUP",
        "efficiency_reason":"MOVEMENT_WARMUP",
        "window_evidence":[],"window_quality_flags":[],"baseline_evidence":[]
    }
    if len(history)>=n+1:
        move=history[-(n+1):]
        anchor=move[0]
        c=[exact(b.c) for b in move]
        d=c[-1]-c[0]
        m=abs(d)
        path=sum((abs(b-a) for a,b in zip(c,c[1:])),Fraction(0))
        result.update(anchor_end_us=anchor.end,anchor_close=anchor.c,
            displacement=decimal_string(d),magnitude=decimal_string(m),**{"return":ratio_string(d/c[0])},
            rate=ratio_string(d/(c[0]*n)),direction="UP" if d>0 else "DOWN" if d<0 else "FLAT",
            path=decimal_string(path),efficiency=ratio_string(m/path) if path else None,
            movement_reason="OK",efficiency_reason="OK" if path else "ZERO_PATH",
            window_evidence=[b.evidence for b in move],
            window_quality_flags=sorted({flag for b in move for flag in b.flags}))
        if len(history)==n+w+1:
            pre=history[:w+1]  # predecessor + W TRs, final bar is anchor
            b=median([true_range(curr,prior) for prior,curr in zip(pre,pre[1:])])
            result.update(baseline=decimal_string(b),baseline_fraction=ratio_string(b/c[0]),
                impulse=ratio_string(m/b) if b else None,baseline_reason="OK",
                impulse_reason="OK" if b else "ZERO_BASELINE",
                baseline_evidence=[x.evidence for x in pre],
                window_quality_flags=sorted({flag for x in history for flag in x.flags}))
    return replace(state,identity=identity,island=island,segment=result["segment"],
                   contiguous_count=count,history=history,
                   last_reset=tuple(causes) if causes else state.last_reset),result


def checkpoint(replay,state):
    """Bind the original P0 checkpoint position and lane state in one digest."""
    if replay.replay_timestamp_us != (state.history[-1].detection if state.history else None):
        raise InputError("P0/state checkpoint position mismatch")
    body=replay.checkpoint(state.snapshot())
    return {"body":body,"sha256":sha256_bytes(canonical_json_bytes(body))}


def restore_checkpoint(replay,envelope,profile,identity,expected_offset,expected_hash):
    """Trusted caller supplies expected offset/hash; original P0 validates dataset/clock."""
    if not isinstance(envelope,dict):
        raise InputError("Invalid checkpoint envelope")
    body=envelope.get("body")
    if (not isinstance(body,dict) or envelope.get("sha256")!=expected_hash or
        sha256_bytes(canonical_json_bytes(body))!=expected_hash):
        raise InputError("Checkpoint digest mismatch")
    if type(expected_offset) is not int or body.get("next_batch_index")!=expected_offset:
        raise InputError("Checkpoint offset mismatch")
    s=State.restore(body["module_state"],profile,identity)
    if body.get("replay_timestamp_us") != (s.history[-1].detection if s.history else None):
        raise InputError("P0/state clock mismatch")
    replay.restore(body)
    return s
