"""Delay simulator for one carrier day.

A flight's departure is built from three parts:
  base  = the later of its schedule and the time its aircraft is ready
  ready = arrival of the aircraft's previous flight + minimum turnaround for the type
  extra = delay that belongs to the flight itself (weather, traffic, crew, slow turnaround)

A swap changes the aircraft, so it changes `ready`. The extra part and the recorded block time
stay with the flight. All times are minutes after 00:00 UTC on the service date.
"""
import json
from dataclasses import dataclass, field
from statistics import median

from .days import CARRIER
from .ingest import ROOT

PARAMS = ROOT / "reports" / "sim_params.json"
WIDE_BODY = ("Boeing 767", "Boeing 777", "Boeing 787", "Airbus A330", "Airbus A350")
MAX_IDLE = 240  # A longer gap may hide an international round trip that BTS omits.
HOLD_FLIGHTS = 5
NOTICE = 30     # A swapped flight leaves no earlier than this many minutes after the decision.


@dataclass(frozen=True)
class Flight:
    id: int
    tail: str | None
    number: str
    origin: str
    dest: str
    sched_dep: float
    sched_arr: float
    cancelled: bool = False
    rec_dep: float | None = None
    rec_arr: float | None = None
    base: float | None = None   # recorded base, filled by make_day
    extra: float = 0.0


@dataclass(frozen=True)
class Swap:
    """Two aircraft trade all their remaining flights, starting with one flight each."""
    time: float
    flight_a: int
    flight_b: int


@dataclass
class Day:
    flights: dict
    chains: dict                # tail -> flight ids in schedule order
    groups: dict                # tail -> model group
    turns: dict                 # model group -> minutes
    locked: set = field(default_factory=set)   # tails whose record is not usable
    holds: dict = field(default_factory=dict)  # (airport, hour) -> typical extra delay


class Chains(dict):
    """Aircraft to flight ids. `release` holds the earliest departure of each swapped flight."""

    def __init__(self, chains, release=None):
        super().__init__(chains)
        self.release = dict(getattr(chains, "release", {}) if release is None else release)

    def only(self, tails):
        return Chains({t: self[t] for t in tails}, self.release)


class InvalidSwap(ValueError):
    pass


def turn_for(day, tail):
    return day.turns.get(day.groups.get(tail), day.turns["default"])


def usable(flights):
    """A chain is usable when flown flights connect, have times and stay in order."""
    flown = [f for f in flights if not f.cancelled]
    if any(f.rec_dep is None or f.rec_arr is None for f in flown):
        return False
    return all(a.dest == b.origin and a.rec_arr <= b.rec_dep for a, b in zip(flown, flown[1:]))


def make_day(flights, groups, turns):
    """Split each recorded delay into the part passed on by the aircraft and the flight's own part."""
    by_tail = {}
    for f in sorted(flights, key=lambda f: (f.sched_dep, f.id)):
        if f.tail:
            by_tail.setdefault(f.tail, []).append(f)
    day = Day({f.id: f for f in flights}, Chains({t: tuple(f.id for f in c) for t, c in by_tail.items()}), groups, turns)
    extras = {}
    for tail, chain in by_tail.items():
        if tail not in groups or not usable(chain):
            day.locked.add(tail)
            continue
        ready = float("-inf")
        for f in chain:
            if f.cancelled:
                continue
            base = max(f.sched_dep, ready)
            day.flights[f.id] = Flight(**{**f.__dict__, "base": base, "extra": f.rec_dep - base})
            extras.setdefault((f.origin, int(base // 60)), []).append(f.rec_dep - base)
            ready = f.rec_arr + turn_for(day, tail)
    day.holds = {k: median(v) for k, v in extras.items() if len(v) >= HOLD_FLIGHTS and median(v) > 0}
    return day


def simulate(day, chains=None):
    """Return {flight id: (departure, arrival)} for every flown flight of the usable aircraft."""
    out, chains = {}, chains or day.chains
    for tail, ids in chains.items():
        if tail in day.locked:
            continue
        ready = float("-inf")
        for i in ids:
            f = day.flights[i]
            if f.cancelled:
                continue
            release = chains.release.get(i, float("-inf"))
            base = max(f.sched_dep, ready, release)
            extra = f.extra
            if base < f.base:
                # An earlier departure may meet the hold that other flights met at that hour.
                extra = max(extra, day.holds.get((f.origin, int(base // 60)), extra))
            earliest = f.sched_dep + min(0.0, f.rec_dep - f.sched_dep)
            dep = max(base + extra, earliest, release)
            arr = dep + (f.rec_arr - f.rec_dep)
            out[i] = (dep, arr)
            ready = arr + turn_for(day, tail)
    return out


def total_delay(day, times):
    """Sum of arrival delay minutes. Early arrivals count as zero, as in the BTS field."""
    return sum(max(0.0, arr - day.flights[i].sched_arr) for i, (_, arr) in times.items())


def apply_swap(day, chains, swap):
    """Return new chains, or raise InvalidSwap with the reason."""
    where = {i: (t, n) for t, ids in chains.items() for n, i in enumerate(ids)}
    if swap.flight_a not in where or swap.flight_b not in where:
        raise InvalidSwap("unknown flight")
    (ta, na), (tb, nb) = where[swap.flight_a], where[swap.flight_b]
    fa, fb = day.flights[swap.flight_a], day.flights[swap.flight_b]
    if ta == tb:
        raise InvalidSwap("both flights use the same aircraft")
    if ta in day.locked or tb in day.locked:
        raise InvalidSwap("aircraft record is not usable")
    if day.groups[ta] != day.groups[tb]:
        raise InvalidSwap("different aircraft type")
    if day.groups[ta].startswith(WIDE_BODY):
        raise InvalidSwap("wide body aircraft are not swapped")
    if fa.origin != fb.origin:
        raise InvalidSwap("different airport")
    times = simulate(day, chains)
    for f, tail, n in ((fa, ta, na), (fb, tb, nb)):
        if f.id in times and times[f.id][0] <= swap.time:
            raise InvalidSwap("flight already departed")
        if f.cancelled and f.sched_dep <= swap.time:
            raise InvalidSwap("flight is cancelled")
        if n:
            before = day.flights[chains[tail][n - 1]]
            if f.sched_dep - before.sched_arr >= MAX_IDLE:
                raise InvalidSwap("aircraft may be on an unseen flight")
    new = Chains(chains)
    new.release.update({fa.id: swap.time + NOTICE, fb.id: swap.time + NOTICE})
    new[ta] = chains[ta][:na] + chains[tb][nb:]
    new[tb] = chains[tb][:nb] + chains[ta][na:]
    for t in (ta, tb):
        flown = [day.flights[i] for i in new[t] if not day.flights[i].cancelled]
        if any(a.dest != b.origin for a, b in zip(flown, flown[1:])):
            raise InvalidSwap("aircraft is not at the airport")
    return new


def run_plan(day, swaps):
    """Apply swaps in time order. Return the times, the chains and the rejected swaps."""
    chains, rejected = day.chains, []
    for s in sorted(swaps, key=lambda s: (s.time, s.flight_a, s.flight_b)):
        try:
            chains = apply_swap(day, chains, s)
        except InvalidSwap as reason:
            rejected.append((s, str(reason)))
    return simulate(day, chains), chains, rejected


def load_params():
    return json.loads(PARAMS.read_text())


def load_day(con, date, turns, carrier=CARRIER):
    """Read one service date. A diverted flight that reached its destination keeps its final arrival."""
    cur = con.execute("""select flight_id, tail, flight_number, origin, dest,
        date_diff('second', cast(flight_date as timestamp), crs_dep_utc) / 60.0,
        date_diff('second', cast(flight_date as timestamp), crs_arr_utc) / 60.0, cancelled,
        case when not cancelled then date_diff('second', cast(flight_date as timestamp), dep_utc) / 60.0 end,
        case when cancelled then null
             when diverted then case when div_reached then
               date_diff('second', cast(flight_date as timestamp), crs_arr_utc) / 60.0 + div_arr_delay end
             else date_diff('second', cast(flight_date as timestamp), arr_utc) / 60.0 end
      from flights where carrier = ? and flight_date = ? order by flight_id""", [carrier, date])
    flights = [Flight(*r) for r in cur.fetchall()]
    groups = dict(con.execute("select tail, model_group from fleet where model_group is not null").fetchall())
    return make_day(flights, groups, turns)
