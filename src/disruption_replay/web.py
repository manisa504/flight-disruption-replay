"""The app that runs on Cloud Run: replay one day, approve swaps, read the results and the weather outlook.

Run: BIGQUERY_DATASET=project.dataset python -m disruption_replay.web
     python -m disruption_replay.web --local      use the local database in place of BigQuery
It replays saved plans and never calls a model.
"""
import json
import os
import re
import sys
import tempfile
import threading
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .agent import LIMITS_NOTE, stored_planner
from .cloud_data import bigquery_rows, day_database
from .days import HUBS
from .ingest import DB, ROOT
from .outlook import live_outlook
from .planners import DECISION_HOURS, replay
from .simulator import load_day, simulate, total_delay
from .view import project, view_at
from .weather import storm_minutes

REPORTS = ROOT / "reports"
PLANS = REPORTS / "plans" / "development"
PAGE = Path(__file__).with_name("app.html")
END = DECISION_HOURS[-1] + 1        # the clock position after the last decision, where the outcome is shown
MAX_BODY = 100_000
NOTICE = "This is a research demo and not an operational aviation tool."
AGENT_NOTE = ("The agent was tested on 10 development days only. After that the model budget was closed, so no model was called "
              "for the 20 held out days. On the development days the agent was about equal to the optimizer.")
HEADERS = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; "
                                      "base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
           "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}


class BadRequest(ValueError):
    pass


class App:
    def __init__(self, rows):
        self.rows, self.lock = rows, threading.Lock()
        self.days = sorted(p.stem for p in PLANS.glob("*.json"))
        self.params = json.loads((REPORTS / "plan_params.json").read_text())
        self.load = lru_cache(maxsize=len(self.days))(self.load)

    def load(self, date):
        con = day_database(self.rows, date)
        day = load_day(con, date, self.params["turns"])
        if not day.flights:
            raise RuntimeError("no flights were found for this day")
        forecasts = {h * 60: storm_minutes(con, HUBS, date, h * 60) for h in DECISION_HOURS}
        con.close()
        return day, forecasts

    def replay(self, date, hour, approved):
        """The day as a controller could know it at `hour`, with and without the approved swaps."""
        if not isinstance(date, str) or date not in self.days:
            raise BadRequest("Choose one of the listed days.")
        if type(hour) is not int or not DECISION_HOURS[0] <= hour <= END:
            raise BadRequest("Choose one of the listed hours.")
        if not isinstance(approved, list) or len(approved) > 200 or not all(isinstance(a, str) for a in approved):
            raise BadRequest("The list of approved swaps is not valid.")
        with self.lock:                      # one load for each day, even with several visitors
            day, forecasts = self.load(date)
        now, final, approved = min(hour, DECISION_HOURS[-1]) * 60, hour == END, set(approved)
        key = lambda s: f"{s.time}-{s.flight_a}-{s.flight_b}"
        # A swap that belongs to a later hour is never applied, because it is not visible yet.
        result = replay(day, stored_planner(PLANS / f"{date}.json"), self.params, forecasts.get,
                        lambda swap, view: swap.time <= now and key(swap) in approved)
        log = {key(x["swap"]): x for x in result["log"]}
        swaps = []
        for decision in json.loads((PLANS / f"{date}.json").read_text())["decisions"]:
            for p in decision["plan"] if decision["now"] <= now else []:
                s = p["swap"]
                name = f"{s['time']}-{s['flight_a']}-{s['flight_b']}"
                x = log[name]
                state = "applied" if x["applied"] else "waiting" if x["reason"] == "rejected by the person" else "not possible"
                swaps.append({"id": name, "hour": decision["now"] // 60, **p["facts"], "state": state,
                              "why_not": x["reason"] if state == "not possible" else None})
        out = {"date": date, "hour": hour, "final": final, "swaps": swaps, "limits": LIMITS_NOTE, "behind": []}
        if final:
            return {**out, "no_action": round(total_delay(day, simulate(day))), "with_swaps": round(total_delay(day, result["times"]))}
        view = view_at(day, now, result["times"], result["chains"], forecasts[now])
        expected = project(view, self.params)
        plain = project(view_at(day, now, forecast=forecasts[now]), self.params)
        late = [(expected[r["id"]][1] - r["sched_arr"], r) for a in view["aircraft"].values() for r in a["flights"] if r["status"] == "scheduled"]
        late = sorted((x for x in late if x[0] >= 15), key=lambda x: (-x[0], x[1]["id"]))
        behind = [{"flight": r["flight"], "origin": r["origin"], "dest": r["dest"], "due": r["sched_dep"], "late": round(d)} for d, r in late[:10]]
        return {**out, "no_action": round(total_delay(day, plain)), "with_swaps": round(total_delay(day, expected)),
                "behind": behind, "behind_count": len(late)}

    def summary(self):
        """Results that were measured before deployment. Nothing is recalculated here."""
        keep = ("saved_pct_of_all", "daily_saved_pct_interval", "days_better", "swaps")
        def part(name):
            g = json.loads((REPORTS / name).read_text())
            return {"days": g["days"], "methods": {m: {k: v[k] for k in keep} for m, v in g["methods"].items()}}
        return {"days": self.days, "hours": [*DECISION_HOURS, END], "held_out": part("gate4.json"), "development": part("gate3.json"),
                "notice": NOTICE, "agent_note": AGENT_NOTE}

    def outlook(self):
        return live_outlook(cache=Path(tempfile.gettempdir()) / "outlook_cache.json")


def make_server(app, port, host="127.0.0.1"):
    class Handler(BaseHTTPRequestHandler):
        timeout = 30

        def send(self, status, body, kind="application/json"):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            for k, v in {**HEADERS, "Content-Type": f"{kind}; charset=utf-8", "Content-Length": str(len(body))}.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def answer(self, make):
            try:
                self.send(200, make())
            except BadRequest as error:
                self.send(400, {"error": str(error)})
            except BrokenPipeError:
                pass
            except Exception as error:       # the visitor sees a plain message, the log gets the reason
                print(json.dumps({"severity": "ERROR", "message": f"{type(error).__name__}: {error}"[:500]}), flush=True)
                self.send(503, {"error": "The replay is unavailable now. Try again in a minute."})

        def do_GET(self):
            if self.path == "/":
                return self.send(200, PAGE.read_bytes(), "text/html")
            make = {"/api/summary": app.summary, "/api/outlook": app.outlook}.get(self.path)
            return self.answer(make) if make else self.send(404, {"error": "There is no such page."})

        def do_POST(self):
            size = self.headers.get("Content-Length", "")
            if self.path != "/api/replay":
                return self.send(404, {"error": "There is no such page."})
            if not re.fullmatch(r"\d{1,9}", size) or int(size) > MAX_BODY:
                self.close_connection = True
                self.rfile.read(min(int(size), 2 * MAX_BODY) if size.isdigit() else 0)
                return self.send(413, {"error": "The request is too large."})
            try:
                body = json.loads(self.rfile.read(int(size)))
                values = body["date"], body["hour"], body["approved"]
            except (ValueError, KeyError, TypeError):
                return self.send(400, {"error": "The request is not valid."})
            self.answer(lambda: app.replay(*values))

        def log_message(self, *args):        # Cloud Run already writes one log line for each request
            pass
    return ThreadingHTTPServer((host, port), Handler)


def local_rows():
    import duckdb
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set timezone='UTC'")

    def rows(sql, values):
        text = re.sub(r"@(\w+)", r"$\1", re.sub(r"`[^`]*\.(\w+)`", r"\1", sql))
        return con.execute(text, {k: v for k, v in values.items() if f"${k}" in text}).fetchall()
    return rows


def main():
    local = "--local" in sys.argv
    server = make_server(App(local_rows() if local else bigquery_rows()), int(os.environ.get("PORT", 8080)), "127.0.0.1" if local else "0.0.0.0")
    print(json.dumps({"severity": "INFO", "message": "The app is ready."}), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
