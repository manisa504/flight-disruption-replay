"""Checks that run inside Google Cloud with the app's own account. Each check prints one line.

Run: BIGQUERY_DATASET=project.dataset python -m disruption_replay.live_checks
"""
import csv
import json
import os
import sys
from pathlib import Path

from .cloud_data import TABLES, bigquery_rows
from .ingest import ROOT
from .outlook import live_outlook
from .web import END, App


def refused(rows, sql, words):
    """True when BigQuery refuses the statement for the expected reason."""
    try:
        rows(sql, {})
    except Exception as error:
        return any(w in str(error) for w in words), str(error).split("\n")[0][:200]
    return False, "the statement was accepted"


def run_checks(rows, dataset, outlook=live_outlook):
    app, out = App(rows), {}
    published = {r["day"]: round(float(r["delay_minutes"])) for r in csv.DictReader(open(ROOT / "reports" / "agent_development_results.csv"))}
    for date in app.days:
        ids = [s["id"] for s in app.replay(date, END, [])["swaps"]]
        found = app.replay(date, END, ids)["with_swaps"]
        out[f"replay of {date} equals the published result"] = (found == published[date], f"{found} minutes")
    whole = "flight_date between '2026-06-01' and '2026-09-30'"
    out["a query above the cost cap is refused"] = refused(
        rows, f"select {', '.join(TABLES['flights'])} from `{dataset}.flights` where {whole}", ["bytes billed"])
    out["a query without a date is refused"] = refused(rows, f"select tail from `{dataset}.flights`", ["partition"])
    out["the app account cannot delete rows"] = refused(
        rows, f"delete from `{dataset}.fleet` where false", ["denied", "permission"])
    live = outlook(cache=Path("/tmp/check_cache.json"))
    out["the live outlook answers"] = (live["available"], live.get("reason", f"{len(live.get('hours', []))} hours"))
    return out


def main():
    results = run_checks(bigquery_rows(), os.environ["BIGQUERY_DATASET"])
    for name, (ok, detail) in results.items():
        print(json.dumps({"severity": "INFO" if ok else "ERROR", "message": "CHECK", "check": name, "passed": ok, "detail": detail}), flush=True)
    sys.exit(0 if all(ok for ok, _ in results.values()) else 1)


if __name__ == "__main__":
    main()
