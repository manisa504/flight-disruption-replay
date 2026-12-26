"""Run the agent once for each development day and save its plans.

Run: python -m disruption_replay.run_agent 2026-07-10     (or "all" for the development days)
A saved day is never planned again. Scores always come from replaying the saved plan.
"""
import json
import os
import sys

import duckdb

from .agent import gemini_agent, save_plan, stored_planner
from .compare import refuse_held_out, score
from .days import HUBS
from .ingest import DB, ROOT
from .planners import replay
from .simulator import load_day
from .validate import day_sets
from .weather import storm_minutes

PLANS = ROOT / "reports" / "plans" / "development"


def main():
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    dates = day_sets(con)["development"] if sys.argv[1] == "all" else sys.argv[1:]
    refuse_held_out(dates)
    params = json.loads((ROOT / "reports" / "plan_params.json").read_text())
    for date in dates:
        day, path = load_day(con, date, params["turns"]), PLANS / f"{date}.json"
        forecasts = lambda now: storm_minutes(con, HUBS, date, now)
        if not path.exists():
            agent = gemini_agent()
            first = replay(day, agent, params, forecasts)
            save_plan(path, date, os.environ["GEMINI_MODEL"], agent.records)
            print(f"  planning took {first['seconds']:.0f} seconds")
        saved = json.loads(path.read_text())["decisions"]
        result = replay(day, stored_planner(path), params, forecasts)
        outcomes = {}
        for d in saved:
            outcomes[d["outcome"]] = outcomes.get(d["outcome"], 0) + 1
        by = [p["reason_by"] for d in saved for p in d["plan"]]
        print(date, score(day, result), f"cost ${sum(d['cost'] for d in saved):.3f}", f"tokens {sum(d['tokens'] for d in saved)}",
              outcomes, f"refused {sum(len(d['rejected']) for d in saved)}", f"model reasons {by.count('model')} of {len(by)}", flush=True)


if __name__ == "__main__":
    main()
