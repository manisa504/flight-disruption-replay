"""Gate 1. Fit the turnaround times, then measure simulator error on days that were not used to fit.

Run: python -m disruption_replay.validate
Writes reports/sim_params.json, reports/sim_error_by_day.csv and reports/gate1.json.
"""
import csv
import json
from dataclasses import replace
from statistics import mean, median

import duckdb

from .days import CARRIER, FIRST_DAY, HUBS, LAST_DAY
from .ingest import DB, ROOT
from .simulator import PARAMS, WIDE_BODY, load_day, simulate, total_delay, turn_for
from .view import project, view_at

REPORTS = ROOT / "reports"
TURN_PERCENTILE = 0.10     # the shortest tenth of turnarounds under time pressure
MIN_TURNS = 100
HOURS_UTC = (14, 16, 18, 20, 22)


def day_sets(con):
    d = json.loads((REPORTS / "gate0.json").read_text())["days"]
    normal, dev, held = d["normal_days"], d["proposed_development"], d["proposed_held_out"]
    every = [str(r[0]) for r in con.execute("select day from day_types where day between ? and ? order by day",
                                            [FIRST_DAY, LAST_DAY]).fetchall()]
    used = set(normal + dev + held)
    return {"fit": [x for x in every if x not in used], "normal": normal, "development": dev}


def fit_turns(con, days):
    """Tenth percentile of turnarounds when the aircraft arrived under 25 minutes before its next departure."""
    rows = con.execute("""
      select g.model_group, count(*) as n, quantile_cont(date_diff('second', l.prev_arr_utc, l.dep_utc) / 60.0, ?) as q
      from links l join flights f using (flight_id) join fleet g on g.tail = l.tail
      join chains c on c.carrier = l.carrier and c.tail = l.tail and c.flight_date = l.flight_date
      where l.carrier = ? and c.status = 'clean' and list_contains(?, cast(l.flight_date as text))
        and l.prev_arr_utc > f.crs_dep_utc - interval 25 minute
      group by rollup (g.model_group) order by g.model_group""", [TURN_PERCENTILE, CARRIER, days]).fetchall()
    turns = {g: round(q, 1) for g, n, q in rows if g and n >= MIN_TURNS}
    turns["Boeing 767-300"] = round(next(q for g, n, q in rows if g == "Boeing 767-300"), 1)
    # Other wide body types have too few cases. They use the 767 value and are never swapped.
    turns["default"] = turns["Boeing 767-300"]
    return turns, {g or "all": n for g, n, q in rows}


def fit_projection(days):
    """Typical delay that belongs to a flight itself, and typical change in block time."""
    extra, block = {}, []
    for day in days:
        for f in day.flights.values():
            if f.base is None:
                continue
            key = ("hub" if f.origin in HUBS else "other") + ("_late" if f.base > f.sched_dep else "_on_time")
            extra.setdefault(key, []).append(f.extra)
            block.append((f.rec_arr - f.rec_dep) - (f.sched_arr - f.sched_dep))
    return {"extra": {k: round(median(v), 1) for k, v in sorted(extra.items())}, "block_change": round(median(block), 1)}


def summary(errors):
    a = sorted(abs(e) for e in errors)
    return {"flights": len(a), "mean_abs": round(mean(a), 1), "median_abs": round(median(a), 1),
            "p90_abs": round(a[int(0.9 * (len(a) - 1))], 1), "bias": round(mean(errors), 1)}


def next_flight_test(days, params):
    """Predict a departure from the real arrival of the same aircraft just before it."""
    model, on_time, inherit = [], [], []
    for day in days:
        for f, prev in pairs(day):
            turn = turn_for(day, f.tail)
            ready = prev.rec_arr + turn
            if ready <= f.sched_dep:
                continue
            key = ("hub" if f.origin in HUBS else "other") + "_late"
            model.append(ready + params["extra"][key] - f.rec_dep)
            on_time.append(f.sched_dep - f.rec_dep)
            inherit.append(f.sched_dep + max(0.0, prev.rec_arr - prev.sched_arr) - f.rec_dep)
    return {"simulator": summary(model), "assume_on_time": summary(on_time), "copy_previous_delay": summary(inherit)}


def pairs(day):
    for tail, ids in day.chains.items():
        if tail not in day.locked:
            flown = [day.flights[i] for i in ids if not day.flights[i].cancelled]
            yield from zip(flown[1:], flown)


def hour_test(days, params):
    """Project the rest of the day from what was visible at each hour."""
    out = {}
    for hour in HOURS_UTC:
        model, on_time, totals = [], [], []
        for day in days:
            view = view_at(day, hour * 60)
            waiting = [r["id"] for a in view["aircraft"].values() for r in a["flights"]
                       if r["status"] == "scheduled" and not day.flights[r["id"]].cancelled]
            guess = project(view, params)
            real = pred = 0.0
            for i in waiting:
                f = day.flights[i]
                model.append(guess[i][1] - f.rec_arr)
                on_time.append(f.sched_arr - f.rec_arr)
                real += max(0.0, f.rec_arr - f.sched_arr)
                pred += max(0.0, guess[i][1] - f.sched_arr)
            totals.append((pred, real))
        out[f"{hour}:00"] = {"simulator": summary(model), "assume_on_time": summary(on_time),
                             "total_minutes_predicted": round(sum(p for p, _ in totals)),
                             "total_minutes_recorded": round(sum(r for _, r in totals))}
    return out


def carrier_label_test(con, days, dates):
    """Compare the passed on delay with the late aircraft minutes that the airline reported."""
    ours, theirs = [], []
    for day, date in zip(days, dates):
        label = dict(con.execute("""select flight_id, coalesce(late_aircraft_delay, 0) from flights
          where carrier = ? and flight_date = ? and arr_delay >= 15""", [CARRIER, date]).fetchall())
        for f in day.flights.values():
            if f.base is not None and f.id in label:
                ours.append(min(f.base - f.sched_dep, max(0.0, f.rec_arr - f.sched_arr)))
                theirs.append(label[f.id])
    mx, my = mean(ours), mean(theirs)
    cov = sum((x - mx) * (y - my) for x, y in zip(ours, theirs))
    r = cov / (sum((x - mx) ** 2 for x in ours) * sum((y - my) ** 2 for y in theirs)) ** 0.5
    return {**summary([x - y for x, y in zip(ours, theirs)]), "correlation": round(r, 3),
            "simulator_minutes": round(sum(ours)), "airline_minutes": round(sum(theirs))}


def reachable_delay(days):
    """How much recorded delay came with the aircraft. A swap can only act on this part."""
    total = passed = narrow = 0.0
    for day in days:
        for f in day.flights.values():
            if f.base is None:
                continue
            late = max(0.0, f.rec_arr - f.sched_arr)
            part = min(late, f.base - f.sched_dep)
            total, passed = total + late, passed + part
            if not day.groups[f.tail].startswith(WIDE_BODY):
                narrow += part
    return {"total_minutes": round(total), "from_aircraft": round(passed), "from_aircraft_pct": round(100 * passed / total, 1),
            "narrow_body_pct": round(100 * narrow / total, 1)}


def leakage_test(day):
    """Move every later event on a real day. The view at each hour must not change."""
    base = simulate(day)
    for hour in HOURS_UTC:
        now = hour * 60
        changed = dict(day.flights)
        for i, (dep, arr) in base.items():
            f = day.flights[i]
            if dep > now:
                changed[i] = replace(f, extra=f.extra + 45, rec_dep=f.rec_dep + 45, rec_arr=f.rec_arr + 45,
                                     cancelled=f.sched_dep > now and i % 7 == 0)
            elif arr > now:
                changed[i] = replace(f, rec_arr=f.rec_arr + 45)
        other = replace(day, flights=changed)
        later = simulate(other)
        if later == base or view_at(other, now, later) != view_at(day, now, base):
            return False
    return True


def main():
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    sets = day_sets(con)
    turns, turn_counts = fit_turns(con, sets["fit"])
    days = {k: [load_day(con, d, turns) for d in v] for k, v in sets.items()}
    params = {"fit_days": len(sets["fit"]), "turns": turns, **fit_projection(days["fit"])}
    PARAMS.write_text(json.dumps(params, indent=2) + "\n")
    out = {"carrier": CARRIER, "days": {k: len(v) for k, v in sets.items()}, "turn_cases": turn_counts}
    by_day = []
    for name in ("normal", "development"):
        group = days[name]
        flown = sum(1 for d in group for f in d.flights.values() if not f.cancelled)
        used = sum(1 for d in group for f in d.flights.values() if f.base is not None)
        out[name] = {
            "flown_flights": flown, "simulated_flights": used, "simulated_pct": round(100 * used / flown, 2),
            "largest_rebuild_error": round(max(abs(t[k] - (f.rec_dep, f.rec_arr)[k]) for d in group
                                               for i, t in simulate(d).items() for f in [d.flights[i]] for k in (0, 1)), 6),
            "next_flight": next_flight_test(group, params), "hour_view": hour_test(group, params),
            "airline_label": carrier_label_test(con, group, sets[name]),
            "reachable": reachable_delay(group),
            "leakage_test_passed": all(leakage_test(d) for d in group)}
        for d, date in zip(group, sets[name]):
            view = hour_test([d], params)["18:00"]
            by_day.append({"day": date, "type": name, "recorded_delay_minutes": round(total_delay(d, simulate(d))),
                           "after_18_utc_predicted": view["total_minutes_predicted"],
                           "after_18_utc_recorded": view["total_minutes_recorded"],
                           "mean_abs_error": view["simulator"]["mean_abs"]})
    with open(REPORTS / "sim_error_by_day.csv", "w", newline="") as f:
        w = csv.DictWriter(f, by_day[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(by_day)
    (REPORTS / "gate1.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"params": params, **out}, indent=1))


if __name__ == "__main__":
    main()
