"""Gate 6: the app that runs on Google Cloud, and the rules for its setup files."""
import csv
import gzip
import json
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import duckdb
import pytest

from disruption_replay import cloud_data, web
from disruption_replay.ingest import DB

ROOT = Path(__file__).resolve().parents[1]
INFRA = (ROOT / "infra" / "main.tf").read_text()
needs_data = pytest.mark.skipif(not DB.exists(), reason="the prepared data is not on this computer")
DATE = "2026-06-28"


@pytest.fixture(scope="module")
def app():
    return web.App(rows=web.local_rows())


@needs_data
def test_all_swaps_approved_gives_the_published_result(app):
    published = next(r for r in csv.DictReader(open(ROOT / "reports" / "agent_development_results.csv")) if r["day"] == DATE)
    everything = [s["id"] for s in app.replay(DATE, web.END, [])["swaps"]]
    out = app.replay(DATE, web.END, everything)
    assert out["with_swaps"] == round(float(published["delay_minutes"]))
    assert out["final"] is True


@needs_data
def test_fr_07_nothing_changes_until_a_person_approves(app):
    out = app.replay(DATE, web.END, [])
    assert out["with_swaps"] == out["no_action"]
    assert {s["state"] for s in out["swaps"]} == {"waiting"}
    one = app.replay(DATE, web.END, [out["swaps"][0]["id"]])
    assert [s["state"] for s in one["swaps"]].count("applied") == 1
    assert one["with_swaps"] != one["no_action"]


@needs_data
def test_fr_01_later_swaps_and_results_stay_hidden(app):
    early, end = app.replay(DATE, 14, []), app.replay(DATE, web.END, [])
    assert early["final"] is False
    assert 0 < len(early["swaps"]) < len(end["swaps"])
    assert all(s["hour"] <= 14 for s in early["swaps"])
    assert early["no_action"] != end["no_action"]          # an estimate, not the hidden outcome
    assert all("arr" not in f and "dep" not in f for f in early["behind"])
    later = [s["id"] for s in end["swaps"] if s["hour"] > 14]
    assert app.replay(DATE, 14, later) == early             # a swap from the future is ignored


@needs_data
def test_fr_06_limits_are_stated(app):
    assert "crew duty limits" in app.replay(DATE, 14, [])["limits"]


def test_only_days_with_a_saved_plan_are_served():
    app = web.App(rows=lambda *a: pytest.fail("no query expected"))
    held_out = json.loads((ROOT / "reports" / "held_out_days.json").read_text())["days"]
    assert not set(app.days) & set(held_out)
    for bad in (held_out[0], "2026-13-01", "../x", None, 5):
        with pytest.raises(web.BadRequest):
            app.replay(bad, 14, [])
    for hour, approved in ((11, []), ("14", []), (True, []), (14, "x"), (14, [{}]), (14, ["a"] * 1000)):
        with pytest.raises(web.BadRequest):
            app.replay(app.days[0], hour, approved)


def test_summary_says_what_the_agent_result_is_worth():
    s = web.App(rows=None).summary()
    assert s["held_out"]["days"] == 20 and "agent" not in s["held_out"]["methods"]
    assert s["development"]["days"] == 10 and "agent" in s["development"]["methods"]
    assert "not an operational" in s["notice"] and "no model was called" in s["agent_note"]


def test_the_app_needs_no_optimizer_or_model_library():
    code = "import sys, disruption_replay.web; print([m for m in ('ortools', 'google.genai') if m in sys.modules])"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT, env={"PYTHONPATH": "src"})
    assert out.stdout.strip() == "[]", out.stderr


class Broken:
    days = ["2026-06-28"]

    def replay(self, *a):
        raise RuntimeError("secret detail")

    def outlook(self):
        return {"available": False, "message": "The weather outlook is unavailable now."}

    def summary(self):
        return {}


@pytest.fixture
def server():
    s = web.make_server(Broken(), 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


def post(url, body):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, method="POST")) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_server_hides_error_details(server):
    status, body = post(server + "/api/replay", b'{"date": "2026-06-28", "hour": 14, "approved": []}')
    assert status == 503 and "secret detail" not in json.dumps(body)
    assert post(server + "/api/replay", b"not json")[0] == 400
    assert post(server + "/api/replay", b"[1]")[0] == 400
    assert post(server + "/api/replay", b"x" * 100_001)[0] == 413


def test_fr_10_outlook_failure_is_plain(server):
    with urllib.request.urlopen(server + "/api/outlook") as r:
        assert json.loads(r.read())["available"] is False


def test_page_says_it_is_a_demo(server):
    with urllib.request.urlopen(server + "/") as r:
        page = r.read().decode()
        assert "default-src 'none'" in r.headers["Content-Security-Policy"]
    assert "not an operational" in page and "Open-Meteo" in page


def test_queries_filter_one_day_and_carry_a_cost_cap():
    seen = []
    cloud_data.day_database(lambda sql, values: seen.append((sql, values)) or [], DATE)
    flights = next(s for s, _ in seen if "flights" in s)
    assert "flight_date = @day" in flights and "*" not in flights
    config = cloud_data.query_settings({"day": DATE})
    assert int(config.maximum_bytes_billed) == cloud_data.MAX_BYTES <= 100 * 1024 ** 2


@needs_data
def test_export_keeps_every_flight_and_no_owner(tmp_path):
    counts = cloud_data.export(tmp_path)
    assert counts["flights"] == duckdb.connect(str(DB), read_only=True).execute("select count(*) from flights").fetchone()[0]
    for name, columns in cloud_data.TABLES.items():
        with gzip.open(tmp_path / f"{name}.csv.gz", "rt") as f:
            header = next(csv.reader(f))
        assert header == list(columns)
        assert not [c for c in header if "owner" in c or "address" in c]


def test_setup_has_no_account_detail():
    for path in (ROOT / "infra").rglob("*"):
        if path.is_file() and ".terraform" not in path.parts and "tfstate" not in path.name and path.name != ".terraform.lock.hcl":
            text = path.read_text(errors="ignore")
            assert not re.search(r"project-[0-9a-f]{8}-|@gmail\.com|[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}|AIza", text), path


def test_setup_limits_cost_and_access():
    assert re.search(r"min_instance_count\s*=\s*0", INFRA) and re.search(r"max_instance_count\s*=\s*1", INFRA)
    assert re.search(r"iap_enabled\s*=\s*true", INFRA)
    assert re.search(r"require_partition_filter\s*=.*true", INFRA)
    assert "allUsers" not in INFRA and "allAuthenticatedUsers" not in INFRA
    assert not re.search(r"roles/(owner|editor|bigquery\.admin|bigquery\.dataEditor)", INFRA)
    assert "google_service_account_key" not in INFRA
    schemas = json.loads((ROOT / "infra" / "schemas.json").read_text())
    assert {k: [c["name"] for c in v] for k, v in schemas.items()} == {k: list(v) for k, v in cloud_data.TABLES.items()}


def test_uploads_hold_no_state_secret_or_raw_data():
    for name in (".gcloudignore", ".dockerignore"):
        lines = (ROOT / name).read_text().split()
        assert lines[0] == "*"                       # nothing is uploaded unless it is listed
        allowed = [x for x in lines if x.startswith("!")]
        assert not [x for x in allowed if "env" in x or "data" in x or "state" in x], name
        if "!infra/" in allowed:
            assert lines.index("infra/*") == lines.index("!infra/") + 1
