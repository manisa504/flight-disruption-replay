"""Swap planners. Every planner sees only the view and obeys the same limits.

The limits were written before any result was seen.
"""
import time as clock

from .days import HUBS
from .simulator import MAX_IDLE, NOTICE, WIDE_BODY, InvalidSwap, Swap, apply_swap, simulate
from .view import project_line, view_at

DECISION_HOURS = range(12, 27)   # 12:00 UTC to 02:00 UTC the next day
HORIZON = 360                    # look at hub departures in the next six hours
MAX_PER_HOUR = 5
MAX_PER_AIRCRAFT = 2             # for each day
MIN_SAVING = 30                  # predicted delay minutes for each swap
LATE = 15                        # a hub departure needs help when its aircraft makes it this late


def line_delay(rows, turn, view, params):
    times = project_line(rows, turn, view, params)
    return sum(max(0.0, times[r["id"]][1] - r["sched_arr"]) for r in rows if r["id"] in times)


def hub_slots(view, params, used):
    """List the hub departures where an aircraft could be exchanged."""
    now, slots = view["now"], []
    for tail, a in sorted(view["aircraft"].items()):
        if a["group"].startswith(WIDE_BODY) or used.get(tail, 0) >= MAX_PER_AIRCRAFT:
            continue
        rows, times = a["flights"], project_line(a["flights"], a["turn"], view, params)
        ready = float("-inf")
        for n, r in enumerate(rows):
            idle = n and r["sched_dep"] - rows[n - 1]["sched_arr"] >= MAX_IDLE
            if (r["status"] == "scheduled" and r["origin"] in HUBS and not idle
                    and now + NOTICE <= times[r["id"]][0] and r["sched_dep"] <= now + HORIZON):
                slots.append({"tail": tail, "n": n, "row": r, "ready": ready, "late": ready - r["sched_dep"]})
            if r["id"] in times:
                ready = times[r["id"]][1] + a["turn"]
    return slots


def night_airport(rows):
    """Last airport of the day, as far as the view shows."""
    return next((r["dest"] for r in reversed(rows) if r["status"] != "cancelled"), None)


def candidates(view, params, used, saving=None):
    """Return legal swaps that help a late hub departure, with the predicted saving of each one."""
    slots, found = hub_slots(view, params, used), []
    aircraft = view["aircraft"]
    delay = {t: line_delay(aircraft[t]["flights"], aircraft[t]["turn"], view, params) for t in sorted({s["tail"] for s in slots})}
    for a in slots:
        if a["late"] < LATE:
            continue
        for b in slots:
            A, B = aircraft[a["tail"]], aircraft[b["tail"]]
            if a["tail"] == b["tail"] or A["group"] != B["group"] or a["row"]["origin"] != b["row"]["origin"]:
                continue
            fa, fb = A["flights"], B["flights"]
            if params.get("same_night_airport") and night_airport(fa) != night_airport(fb):
                continue
            rest = lambda rows, n: [{**rows[n], "release": view["now"] + NOTICE}, *rows[n + 1:]]
            gain = delay[a["tail"]] + delay[b["tail"]] \
                - line_delay(fa[:a["n"]] + rest(fb, b["n"]), A["turn"], view, params) \
                - line_delay(fb[:b["n"]] + rest(fa, a["n"]), B["turn"], view, params)
            swap = Swap(view["now"], a["row"]["id"], b["row"]["id"])
            gain = saving(swap) if saving else gain
            if gain >= MIN_SAVING:
                found.append({"swap": swap, "saving": gain, "a": a, "b": b})
    return found


def no_action(view, params, used):
    return []


def simple_rule(view, params, used):
    """Take the latest hub departure first. Give it the ready aircraft whose own flight leaves last."""
    options, chosen, busy = candidates(view, params, used), [], set()
    for late in sorted({(-c["a"]["late"], c["a"]["row"]["id"]) for c in options}):
        fits = [c for c in options if c["a"]["row"]["id"] == late[1] and not {c["a"]["tail"], c["b"]["tail"]} & busy
                and c["b"]["ready"] <= c["a"]["row"]["sched_dep"]]
        if fits and len(chosen) < MAX_PER_HOUR:
            best = max(fits, key=lambda c: (c["b"]["row"]["sched_dep"], c["b"]["row"]["id"]))
            chosen.append(best["swap"])
            busy |= {best["a"]["tail"], best["b"]["tail"]}
    return chosen


def choose(options):
    """Pick the set of swaps with the largest saving. Each aircraft appears at most once."""
    if not options:
        return []
    from ortools.sat.python import cp_model   # only the optimizer needs this large library

    model = cp_model.CpModel()
    use = [model.new_bool_var(str(i)) for i in range(len(options))]
    for tail in sorted({c[s]["tail"] for c in options for s in "ab"}):
        model.add_at_most_one(u for u, c in zip(use, options) if tail in (c["a"]["tail"], c["b"]["tail"]))
    model.add(sum(use) <= MAX_PER_HOUR)
    # The small index term breaks ties in a fixed way.
    model.maximize(sum(u * (round(10 * c["saving"]) * 100000 - i) for i, (u, c) in enumerate(zip(use, options))))
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = 0
    if solver.solve(model) != cp_model.OPTIMAL:
        raise RuntimeError("The optimizer did not finish.")
    return [c["swap"] for u, c in zip(use, options) if solver.value(u)]


def optimizer(view, params, used):
    return choose(candidates(view, params, used))


METHODS = {"no_action": no_action, "simple_rule": simple_rule, "optimizer": optimizer}


def tails_of(chains, swap):
    return [t for t, ids in chains.items() if swap.flight_a in ids or swap.flight_b in ids]


def replay(day, planner, params, forecasts=None, approve=None):
    """Run one planner through the day.

    `approve(swap, view)` asks a person about each legal swap. Without it, code approves every
    legal swap, which is the rule for the scored test.
    """
    chains, used, log, seconds = day.chains, {}, [], 0.0
    for hour in DECISION_HOURS:
        now = hour * 60
        view = view_at(day, now, simulate(day, chains), chains, forecasts(now) if forecasts else None)
        start = clock.perf_counter()
        swaps = planner(view, params, used)[:MAX_PER_HOUR]
        seconds += clock.perf_counter() - start
        for swap in swaps:
            tails = tails_of(chains, swap)
            try:
                if any(used.get(t, 0) >= MAX_PER_AIRCRAFT for t in tails):
                    raise InvalidSwap("aircraft already swapped twice today")
                changed = apply_swap(day, chains, swap)
                if approve and not approve(swap, view):
                    raise InvalidSwap("rejected by the person")
                chains = changed
            except InvalidSwap as reason:
                log.append({"swap": swap, "applied": False, "reason": str(reason)})
                continue
            for t in tails:
                used[t] = used.get(t, 0) + 1
            log.append({"swap": swap, "applied": True, "reason": None})
    return {"times": simulate(day, chains), "chains": chains, "log": log, "seconds": seconds}


def perfect_foresight(day):
    """Diagnostic only: the same optimizer and limits, scored with the hidden future."""
    from .simulator import total_delay

    def planner(view, params, used, state):
        chains = state.setdefault("chains", day.chains)
        base = {}

        def saving(swap):
            pair = tails_of(chains, swap)
            key = tuple(pair)
            old = chains.only(pair)
            if key not in base:
                base[key] = total_delay(day, simulate(day, old))
            try:
                new = apply_swap(day, old, swap)
            except InvalidSwap:
                return 0
            return base[key] - total_delay(day, simulate(day, new))

        swaps = choose(candidates(view, params, used, saving))
        for s in swaps:
            chains = apply_swap(day, chains, s)
        state["chains"] = chains
        return swaps
    state = {}
    return lambda view, params, used: planner(view, params, used, state)
