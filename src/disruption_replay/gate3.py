"""Gate 3: score the saved agent plans on the development days next to the Gate 2 methods.

Run: python -m disruption_replay.gate3       (no model is called)
"""
import csv
import json
from statistics import mean

import duckdb

from .agent import stored_planner
from .compare import REPORTS, interval, reasons, refuse_held_out, score, summarize
from .days import HUBS
from .ingest import DB
from .planners import candidates, choose, replay
from .run_agent import PLANS
from .simulator import load_day, load_params
from .validate import day_sets
from .weather import storm_minutes


def watch(planner, seen):
    """Pass the planner through, and note what the optimizer would choose from the same view."""
    def both(view, params, used):
        mine, options = planner(view, params, used), candidates(view, params, used)
        if options:
            worth = {c["swap"]: c["saving"] for c in options}
            best = choose(options)
            seen.append(overlap(mine, best, worth))
        return mine
    return both


def overlap(mine, best, worth):
    pair = lambda s: frozenset((s.flight_a, s.flight_b))
    a, b = {pair(s) for s in mine}, {pair(s) for s in best}
    return {"agent": len(a), "optimizer": len(b), "shared": len(a & b), "same": a == b,
            "agent_predicted": sum(worth[s] for s in mine), "optimizer_predicted": sum(worth[s] for s in best)}


def paired(rows, other, mine="agent"):
    """Daily difference in saved percent, one method minus the other."""
    at = {(r["day"], r["method"]): r["delay_minutes"] for r in rows}
    days = sorted({r["day"] for r in rows})
    gaps = [at[d, other] - at[d, mine] for d in days]
    pct = [100 * g / at[d, "no_action"] for g, d in zip(gaps, days)]
    return {"minutes": round(sum(gaps)), "mean_daily_pct": round(mean(pct), 2), "interval": interval(pct),
            f"days_{mine}_better": sum(g > 0 for g in gaps), "days": len(days)}


def main():
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    dates = day_sets(con)["development"]
    refuse_held_out(dates)
    params = json.loads((REPORTS / "plan_params.json").read_text())
    assert params["turns"] == load_params()["turns"]
    with open(REPORTS / "development_results.csv") as f:
        rows = [{k: v if k in ("day", "method") else float(v) if "." in v else int(v) for k, v in r.items()} for r in csv.DictReader(f)]
    passed = {r["day"]: r["from_aircraft"] for r in rows}
    seen, results, decisions, mine = [], [], [], []
    for date in dates:
        day, path = load_day(con, date, params["turns"]), PLANS / f"{date}.json"
        saved = json.loads(path.read_text())
        assert saved["day"] == date
        decisions += saved["decisions"]
        result = replay(day, watch(stored_planner(path), seen), params, lambda now: storm_minutes(con, HUBS, date, now))
        results.append(result)
        mine.append({"day": date, "method": "agent", "from_aircraft": passed[date], **score(day, result)})
    rows += mine
    with open(REPORTS / "agent_development_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, mine[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(mine)
    outcomes, plans = {}, [p for d in decisions for p in d["plan"]]
    for d in decisions:
        outcomes[d["outcome"]] = outcomes.get(d["outcome"], 0) + 1
    asked = [d for d in decisions if d["steps"]]
    total = lambda k: sum(s[k] for s in seen)
    out = {"days": len(dates), "model": saved["model"], "methods": summarize(rows),
           "agent_minus": {m: paired(rows, m) for m in ("simple_rule", "optimizer")},
           "decisions": {"total": len(decisions), "outcomes": outcomes, "refused_proposals": sum(len(d["rejected"]) for d in decisions),
                         "mean_steps": round(mean(d["steps"] for d in asked), 1), "tokens": sum(d["tokens"] for d in decisions),
                         "ledger_cost_usd": round(sum(d["cost"] for d in decisions), 2),
                         "swaps_planned": len(plans), "reasons_from_model": sum(p["reason_by"] == "model" for p in plans)},
           "not_applied": reasons(results),
           "same_view": {"decisions": len(seen), "identical_to_optimizer": sum(s["same"] for s in seen),
                         "agent_swaps": total("agent"), "optimizer_swaps": total("optimizer"), "shared_swaps": total("shared"),
                         "agent_predicted_minutes": round(total("agent_predicted")),
                         "optimizer_predicted_minutes": round(total("optimizer_predicted"))}}
    (REPORTS / "gate3.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
