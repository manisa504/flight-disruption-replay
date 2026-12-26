"""Gate 4: run the methods once on the 20 held out days. No model is called.

Run: python -m disruption_replay.gate4       (refused when a result exists)
"""
import csv
import json

import duckdb

from .compare import HELD_OUT, REPORTS, compare, summarize
from .gate3 import paired
from .ingest import DB
from .planners import METHODS
from .validate import day_sets

RESULT = REPORTS / "gate4.json"


def open_once(result=RESULT):
    if result.exists():
        raise SystemExit("The held out days were already scored. They are used once.")


def worst_days(rows, method="optimizer", count=3):
    """The days with the smallest share of delay saved."""
    base = {r["day"]: r["delay_minutes"] for r in rows if r["method"] == "no_action"}
    pct = {r["day"]: 100 * (1 - r["delay_minutes"] / base[r["day"]]) for r in rows if r["method"] == method}
    return [{"day": d, "saved_pct": round(pct[d], 2)} for d in sorted(pct, key=pct.get)[:count]]


def main():
    open_once()
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    dates, sets = json.loads(HELD_OUT.read_text())["days"], day_sets(con)
    assert len(set(dates)) == 20 and not set(dates) & set(sets["development"] + sets["fit"])
    params = json.loads((REPORTS / "plan_params.json").read_text())
    rows, seconds, refused = compare(con, dates, params, [*METHODS, "perfect_foresight"])
    strict, _, _ = compare(con, dates, {**params, "same_night_airport": True}, METHODS)
    with open(REPORTS / "held_out_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    out = {"days": len(dates), "methods": summarize(rows), "optimizer_minus_simple_rule": paired(rows, "simple_rule", "optimizer"),
           "worst_optimizer_days": worst_days(rows), "not_applied": refused, "same_night_airport": summarize(strict)}
    RESULT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({**out, "planning_seconds_per_day": seconds}))


if __name__ == "__main__":
    main()
