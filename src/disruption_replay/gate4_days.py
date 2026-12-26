"""Describe the held out days after they were scored. This changes no method and no score.

Run: python -m disruption_replay.gate4_days
"""
import csv
import json

import duckdb

from .compare import HELD_OUT, REPORTS
from .days import HUBS
from .gate3 import watch
from .ingest import DB
from .planners import optimizer, replay
from .simulator import load_day
from .weather import storm_minutes


def main():
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    params = json.loads((REPORTS / "plan_params.json").read_text())
    with open(REPORTS / "held_out_results.csv") as f:
        got = {(r["day"], r["method"]): r for r in csv.DictReader(f)}
    rows = []
    for date in json.loads(HELD_OUT.read_text())["days"]:
        day, seen = load_day(con, date, params["turns"]), []
        replay(day, watch(optimizer, seen), params, lambda now: storm_minutes(con, HUBS, date, now))
        flights = list(day.flights.values())
        none, best = got[date, "no_action"], got[date, "optimizer"]
        delay = float(none["delay_minutes"])
        rows.append({"day": date, "flights": len(flights), "cancelled_pct": round(100 * sum(f.cancelled for f in flights) / len(flights), 1),
                     "from_aircraft_pct": round(100 * float(none["from_aircraft"]) / delay, 1),
                     "planned_swaps": sum(s["agent"] for s in seen), "not_applied": int(best["rejected"]),
                     "predicted_saving": round(sum(s["agent_predicted"] for s in seen)),
                     "real_saving": round(delay - float(best["delay_minutes"])),
                     "saved_pct": round(100 * (1 - float(best["delay_minutes"]) / delay), 2),
                     "foresight_saved_pct": round(100 * (1 - float(got[date, "perfect_foresight"]["delay_minutes"]) / delay), 2)})
    rows.sort(key=lambda r: r["saved_pct"])
    with open(REPORTS / "held_out_days_described.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
