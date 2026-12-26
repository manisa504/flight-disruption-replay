"""What a controller could know at a chosen time, and a projection from that knowledge alone.

Run: python -m disruption_replay.view 2026-07-10 18     (hour in UTC)
"""
import sys

import duckdb

from .days import HUBS
from .ingest import DB
from .simulator import load_day, load_params, simulate, turn_for


def view_at(day, now, times=None, chains=None, forecast=None):
    """Return only facts that are visible at `now`. No recorded value after `now` is copied.

    Two facts are given for the whole day because BTS has no better source: the aircraft that
    flew each flight, and the list of aircraft whose record is not usable.
    """
    times = simulate(day) if times is None else times
    chains = chains or day.chains
    aircraft = {}
    for tail, ids in chains.items():
        if tail in day.locked:
            continue
        rows = []
        for i in ids:
            f = day.flights[i]
            row = {"id": i, "flight": f.number, "origin": f.origin, "dest": f.dest,
                   "sched_dep": f.sched_dep, "sched_arr": f.sched_arr, "status": "scheduled"}
            if i in chains.release:
                row["release"] = chains.release[i]
            if f.cancelled:
                if f.sched_dep <= now:
                    row["status"] = "cancelled"
            else:
                dep, arr = times[i]
                if dep <= now:
                    row.update(status="departed", dep=dep)
                if arr <= now:
                    row.update(status="arrived", arr=arr)
            rows.append(row)
        aircraft[tail] = {"group": day.groups[tail], "turn": turn_for(day, tail), "flights": rows}
    view = {"now": now, "aircraft": aircraft}
    if forecast is not None:
        view["forecast"] = forecast
    return view


def storm_expected(view, airport, minute):
    """True when the newest visible forecast shows a thunderstorm at that airport and time."""
    return any(a <= minute < b for a, b in view.get("forecast", {}).get(airport, ()))


def project_line(rows, turn, view, params):
    """Predict the flights of one aircraft in order. Return {flight id: (departure, arrival)}."""
    now, out, ready = view["now"], {}, float("-inf")
    for r in rows:
        if r["status"] == "cancelled":
            continue
        if "dep" in r:
            dep = r["dep"]
        else:
            release = r.get("release", float("-inf"))
            base = max(r["sched_dep"], ready, release)
            key = ("hub" if r["origin"] in HUBS else "other") + ("_late" if ready > r["sched_dep"] else "_on_time")
            table = "storm_extra" if storm_expected(view, r["origin"], base) else "extra"
            dep = max(base + params[table][key], now, release)
        block = r["sched_arr"] - r["sched_dep"] + params["block_change"]
        arr = r["arr"] if "arr" in r else max(dep + block, now)
        out[r["id"]] = (dep, arr)
        ready = arr + turn
    return out


def project(view, params):
    """Predict departure and arrival of every flight from a view. Uses no hidden value."""
    out = {}
    for a in view["aircraft"].values():
        out.update(project_line(a["flights"], a["turn"], view, params))
    return out


def main():
    date, hour = sys.argv[1], int(sys.argv[2])
    params = load_params()
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    day = load_day(con, date, params["turns"])
    view = view_at(day, hour * 60)
    expected = project(view, params)
    rows = [(expected[r["id"]][1] - r["sched_arr"], tail, r) for tail, a in view["aircraft"].items()
            for r in a["flights"] if r["status"] == "scheduled"]
    print(f"{date} {hour:02}:00 UTC. {len(rows)} flights have not departed. The latest expected arrivals are:")
    for delay, tail, r in sorted(rows, key=lambda x: (-x[0], x[2]["id"]))[:10]:
        print(f"  {r['flight']:>5} {r['origin']} to {r['dest']}  {tail}  about {delay:.0f} minutes late")


if __name__ == "__main__":
    main()
