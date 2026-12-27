"""Write the stored results for the public demo.

Run: python -m disruption_replay.demo_data
The day is the development day where the agent's saving is closest to its average over all ten days. The three
swaps are the ones with the largest predicted saving on six different aircraft. Both rules ignore how the swaps turned out.
"""
import csv
import json
import shutil
from datetime import datetime, timedelta
from itertools import product

import duckdb

from .agent import LIMITS_NOTE, stored_planner
from .days import HUBS
from .ingest import DB, ROOT
from .planners import replay, tails_of
from .simulator import InvalidSwap, Swap, apply_swap, load_day, run_plan, simulate, total_delay

REPORTS, OUT = ROOT / "reports", ROOT / "demo" / "src"
STEP = 15


def choose_day():
    read = lambda name: {r["day"]: float(r["delay_minutes"]) for r in csv.DictReader(open(REPORTS / name)) if r["method"] in ("no_action", "agent")}
    base, mine = read("development_results.csv"), read("agent_development_results.csv")
    average = 1 - sum(mine.values()) / sum(base.values())
    return min(sorted(mine), key=lambda d: abs(1 - mine[d] / base[d] - average))


def choose_swaps(day, path, count=3):
    plan = [p for d in json.loads(path.read_text())["decisions"] for p in d["plan"]]
    chosen, used = [], set()
    for p in sorted(plan, key=lambda p: (-p["facts"]["predicted_minutes_saved"], p["swap"]["flight_a"])):
        swap = Swap(**p["swap"])
        tails = tails_of(day.chains, swap)
        try:
            apply_swap(day, day.chains, swap)
        except InvalidSwap:
            continue
        if not used & set(tails):
            used |= set(tails)
            chosen.append((swap, p["facts"], tails))
        if len(chosen) == count:
            return sorted(chosen, key=lambda c: (c[0].time, c[0].flight_a))
    raise RuntimeError("too few separate swaps on this day")


def build():
    date = choose_day()
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    params = json.loads((REPORTS / "plan_params.json").read_text())
    path = REPORTS / "plans" / "development" / f"{date}.json"
    day = load_day(con, date, params["turns"])
    base, swaps = simulate(day), choose_swaps(day, path)
    tails = [t for _, _, pair in swaps for t in pair]
    ids = sorted({*base, *(i for t in tails for i in day.chains[t])}, key=lambda i: (day.flights[i].sched_dep, i))
    index = {i: n for n, i in enumerate(ids)}
    airports = sorted({a for i in ids for a in (day.flights[i].origin, day.flights[i].dest)})
    where = {r[0]: r[1:] for r in con.execute("select iata, round(lat, 3), round(lon, 3) from airports").fetchall()}
    one = lambda x: round(x, 1)
    flights = []
    for i in ids:
        f = day.flights[i]
        times = [one(v) for v in base[i]] if i in base else None
        flights.append([f.number, airports.index(f.origin), airports.index(f.dest), one(f.sched_dep), one(f.sched_arr), times])
    results = {}
    for on in product("01", repeat=len(swaps)):
        picked = [s for o, (s, _, _) in zip(on, swaps) if o == "1"]
        times, chains, refused = run_plan(day, picked)
        if refused:
            raise RuntimeError("a chosen swap was refused")
        results["".join(on)] = times, chains
    last = max(arr for times, _ in results.values() for _, arr in times.values())
    clock = list(range(int(min(d for d, _ in base.values()) // STEP) * STEP - STEP, int(last) + 2 * STEP, STEP))

    def so_far(times, now):
        """Minutes that flights have spent beyond their scheduled arrival up to now."""
        return sum(max(0.0, min(now, arr) - day.flights[i].sched_arr) for i, (_, arr) in times.items())
    zero = datetime.fromisoformat(date)
    storm = []
    for t in clock:
        at = zero + timedelta(minutes=t)
        seen = dict(con.execute("""select hub, arg_max(wx, observed_utc) from metar where observed_utc <= ? and observed_utc > ?
                                   group by hub""", [at, at - timedelta(minutes=75)]).fetchall())
        storm.append([h for h in HUBS if "TS" in (seen.get(h) or "")])
    full = replay(day, stored_planner(path), params)
    no_action = total_delay(day, base)
    alone = lambda n: no_action - total_delay(day, results["".join("1" if i == n else "0" for i in range(len(swaps)))][0])

    def leaves(n):
        """Change in departure minutes of the two swapped flights when only swap n is on. A minus sign means earlier."""
        times = results["".join("1" if i == n else "0" for i in range(len(swaps)))][0]
        return [round(times[i][0] - base[i][0]) if i in base else None for i in (swaps[n][0].flight_a, swaps[n][0].flight_b)]
    return {
        "day": date, "clock": clock, "airports": [[a, *where[a]] for a in airports], "hubs": list(HUBS), "flights": flights,
        "swaps": [{"time": s.time, "airport": f["airport"], "late": index[s.flight_a], "other": index[s.flight_b], "group": day.groups[pair[0]],
                   "ready_late": f["aircraft_ready_minutes_after_due"], "predicted": f["predicted_minutes_saved"], "actual": round(alone(n)), "leaves": leaves(n),
                   "rows": [2 * n, 2 * n + 1]} for n, (s, f, pair) in enumerate(swaps)],
        "tails": tails,
        "rows": {k: [[index[i] for i in chains[t]] for t in tails] for k, (_, chains) in results.items()},
        "changed": {k: {str(index[i]): [one(v) for v in t] for i, t in times.items() if t != base[i]} for k, (times, _) in results.items()},
        "delay_so_far": {k: [round(so_far(times, t)) for t in clock] for k, (times, _) in results.items()},
        "totals": {k: round(total_delay(day, times)) for k, (times, _) in results.items()},
        "in_air": [sum(d <= t < a for d, a in base.values()) for t in clock],
        "overdue": [sum(day.flights[i].sched_dep + 15 <= t < d for i, (d, _) in base.items()) for t in clock],
        "storm": storm, "not_shown": len(day.flights) - len(ids), "cancelled": sum(f.cancelled for f in day.flights.values()),
        "all_swaps": {"count": sum(x["applied"] for x in full["log"]), "total": round(total_delay(day, full["times"]))},
        "limits": LIMITS_NOTE}


def results():
    keep = ("saved_pct_of_all", "daily_saved_pct_interval", "days_better")
    part = lambda name: (lambda g: {"days": g["days"], "methods": {m: {k: v[k] for k in keep} for m, v in g["methods"].items() if m != "no_action"}})(
        json.loads((REPORTS / name).read_text()))
    return {"held_out": part("gate4.json"), "development": part("gate3.json")}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "replay.json").write_text(json.dumps(build(), separators=(",", ":")) + "\n")
    (OUT / "results.json").write_text(json.dumps(results(), indent=1) + "\n")
    shutil.copyfile(REPORTS / "outlook_saved.json", OUT / "outlook.json")


if __name__ == "__main__":
    main()
