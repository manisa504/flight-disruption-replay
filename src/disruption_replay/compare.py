"""Run no action, the simple rule and the optimizer on the development days.

Run: python -m disruption_replay.compare
The held out days are refused here. Gate 4 opens them once.
"""
import csv
import json
import random
from statistics import mean, median

import duckdb

from .days import HUBS
from .ingest import DB, ROOT
from .planners import METHODS, perfect_foresight, replay
from .simulator import load_day, load_params, total_delay
from .validate import day_sets
from .weather import storm_minutes

REPORTS = ROOT / "reports"
HELD_OUT = REPORTS / "held_out_days.json"


def refuse_held_out(dates):
    blocked = set(dates) & set(json.loads(HELD_OUT.read_text())["days"])
    if blocked:
        raise SystemExit(f"These days are held out until Gate 4: {sorted(blocked)}")


def fit_storm_extra(con, dates, turns, base):
    """Typical own delay of a hub flight when the forecast two hours earlier showed a thunderstorm."""
    found = {}
    for date in dates:
        day, cache = load_day(con, date, turns), {}
        for f in day.flights.values():
            if f.base is None or f.origin not in HUBS:
                continue
            hour = int(f.base // 60) - 2
            if hour not in cache:
                cache[hour] = storm_minutes(con, HUBS, date, hour * 60)
            if any(a <= f.base < b for a, b in cache[hour][f.origin]):
                found.setdefault("hub_late" if f.base > f.sched_dep else "hub_on_time", []).append(f.extra)
    return {**base, **{k: round(median(v), 1) for k, v in sorted(found.items())}}, {k: len(v) for k, v in sorted(found.items())}


def interval(values, draws=10000):
    """Bootstrap 95 percent interval of the mean over days, with a fixed seed."""
    rng = random.Random(0)
    means = sorted(mean(rng.choices(values, k=len(values))) for _ in range(draws))
    return [round(means[int(0.025 * draws)], 2), round(means[int(0.975 * draws)], 2)]


def reasons(results):
    out = {}
    for x in (x for r in results for x in r["log"] if not x["applied"]):
        out[x["reason"]] = out.get(x["reason"], 0) + 1
    return dict(sorted(out.items()))


def score(day, result):
    times, applied = result["times"], [x for x in result["log"] if x["applied"]]
    last = lambda chains, t: next((day.flights[i].dest for i in reversed(chains[t]) if not day.flights[i].cancelled), None)
    delay = {i: max(0.0, t[1] - day.flights[i].sched_arr) for i, t in times.items()}
    return {"delay_minutes": round(sum(delay.values()), 1), "late_15": sum(d >= 15 for d in delay.values()),
            "swaps": len(applied), "rejected": len(result["log"]) - len(applied),
            "ends_elsewhere": sum(last(day.chains, t) != last(result["chains"], t) for t in day.chains if t not in day.locked)}


def compare(con, dates, params, methods):
    rows, seconds, results = [], {}, {}
    for date in dates:
        day = load_day(con, date, params["turns"])
        cache = {}
        forecasts = lambda now: cache.setdefault(now, storm_minutes(con, HUBS, date, now))
        passed = sum(min(max(0.0, f.rec_arr - f.sched_arr), f.base - f.sched_dep) for f in day.flights.values() if f.base is not None)
        for name in methods:
            planner = perfect_foresight(day) if name == "perfect_foresight" else METHODS[name]
            result = replay(day, planner, params, forecasts)
            results.setdefault(name, []).append(result)
            seconds[name] = seconds.get(name, 0) + result["seconds"]
            rows.append({"day": date, "method": name, "from_aircraft": round(passed, 1), **score(day, result)})
    return rows, {k: round(v / len(dates), 2) for k, v in seconds.items()}, {k: reasons(v) for k, v in results.items()}


def summarize(rows):
    base = {r["day"]: r for r in rows if r["method"] == "no_action"}
    out = {}
    for name in dict.fromkeys(r["method"] for r in rows):
        mine = [r for r in rows if r["method"] == name]
        saved = [base[r["day"]]["delay_minutes"] - r["delay_minutes"] for r in mine]
        total = sum(b["delay_minutes"] for b in base.values())
        out[name] = {
            "delay_minutes": round(sum(r["delay_minutes"] for r in mine)), "saved_minutes": round(sum(saved)),
            "saved_pct_of_all": round(100 * sum(saved) / total, 2),
            "saved_pct_from_aircraft": round(100 * sum(saved) / sum(b["from_aircraft"] for b in base.values()), 2),
            "mean_daily_saved_pct": round(mean(100 * s / base[r["day"]]["delay_minutes"] for s, r in zip(saved, mine)), 2),
            "daily_saved_pct_interval": interval([100 * s / base[r["day"]]["delay_minutes"] for s, r in zip(saved, mine)]),
            "days_better": sum(s > 0 for s in saved), "days_worse": sum(s < 0 for s in saved),
            "late_15": sum(r["late_15"] for r in mine), "swaps": sum(r["swaps"] for r in mine),
            "rejected": sum(r["rejected"] for r in mine), "ends_elsewhere": sum(r["ends_elsewhere"] for r in mine)}
    return out


def main():
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    sets = day_sets(con)
    if not HELD_OUT.exists():
        days = json.loads((REPORTS / "gate0.json").read_text())["days"]["proposed_held_out"]
        HELD_OUT.write_text(json.dumps({"frozen_on": "2026-12-26", "days": days}, indent=2) + "\n")
    refuse_held_out(sets["development"] + sets["fit"])
    params = load_params()
    params["storm_extra"], cases = fit_storm_extra(con, sets["fit"], params["turns"], params["extra"])
    (REPORTS / "plan_params.json").write_text(json.dumps(params, indent=2) + "\n")
    rows, seconds, rejected = compare(con, sets["development"], params, [*METHODS, "perfect_foresight"])
    with open(REPORTS / "development_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    strict, _, _ = compare(con, sets["development"], {**params, "same_night_airport": True}, METHODS)
    out = {"days": len(sets["development"]), "storm_extra_cases": cases, "methods": summarize(rows), "rejected_reasons": rejected,
           "same_night_airport": summarize(strict)}
    (REPORTS / "gate2.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({**out, "storm_extra": params["storm_extra"], "planning_seconds_per_day": seconds}, indent=1))


if __name__ == "__main__":
    main()
