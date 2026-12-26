"""Let a person approve or reject each swap for one day.

Run: python -m disruption_replay.review 2026-07-10
Decisions are saved in data/prepared/reviews. The optimizer proposes the swaps until the agent is connected.
"""
import json
import sys
from dataclasses import asdict

import duckdb

from .agent import LIMITS_NOTE, code_reason, swap_facts
from .compare import refuse_held_out
from .days import HUBS
from .ingest import DB, ROOT
from .planners import candidates, optimizer, replay
from .simulator import load_day, total_delay
from .weather import storm_minutes


def reviewer(params, ask, show, log):
    """Return an approve function. Only the answer y approves a swap."""
    def approve(swap, view):
        found = next((c for c in candidates(view, params, {}) if c["swap"] == swap), None)
        text = code_reason(swap_facts(found)) if found else f"Swap flights {swap.flight_a} and {swap.flight_b}."
        show(f"\n{int(swap.time // 60) % 24:02}:00 UTC. {text}\n{LIMITS_NOTE}")
        answer = ask("Approve this swap? y or n: ").strip().lower() == "y"
        log.append({"swap": asdict(swap), "text": text, "approved": answer})
        return answer
    return approve


def main():
    date = sys.argv[1]
    refuse_held_out([date])
    params = json.loads((ROOT / "reports" / "plan_params.json").read_text())
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")
    day, log = load_day(con, date, params["turns"]), []
    forecasts = lambda now: storm_minutes(con, HUBS, date, now)
    result = replay(day, optimizer, params, forecasts, reviewer(params, input, print, log))
    before = total_delay(day, replay(day, lambda *a: [], params)["times"])
    path = DB.parent / "reviews" / f"{date}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(log, indent=2) + "\n")
    print(f"\nApproved {sum(x['approved'] for x in log)} of {len(log)} swaps. "
          f"Delay changed from {before:.0f} to {total_delay(day, result['times']):.0f} minutes.")


if __name__ == "__main__":
    main()
