"""Gate 7: the public demo holds stored results only, and its numbers match the reports."""
import csv
import json
import re
from pathlib import Path

import pytest

from disruption_replay.ingest import DB

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
DATA = json.loads((DEMO / "src" / "replay.json").read_text())
SOURCE = "\n".join(p.read_text() for p in (DEMO / "src").glob("*.jsx")) + (DEMO / "index.html").read_text()


def published(name, day, method):
    return next(round(float(r["delay_minutes"])) for r in csv.DictReader(open(ROOT / "reports" / name)) if r["day"] == day and r["method"] == method)


def test_totals_equal_the_reports():
    assert DATA["totals"]["000"] == published("development_results.csv", DATA["day"], "no_action")
    assert DATA["all_swaps"]["total"] == published("agent_development_results.csv", DATA["day"], "agent")
    for key, series in DATA["delay_so_far"].items():
        assert series[-1] == DATA["totals"][key] and series[0] == 0
        assert series == sorted(series) and len(series) == len(DATA["clock"])


def test_the_day_and_swaps_follow_the_written_rule():
    base = {r["day"]: float(r["delay_minutes"]) for r in csv.DictReader(open(ROOT / "reports" / "development_results.csv")) if r["method"] == "no_action"}
    mine = {r["day"]: float(r["delay_minutes"]) for r in csv.DictReader(open(ROOT / "reports" / "agent_development_results.csv"))}
    average = 1 - sum(mine.values()) / sum(base.values())
    assert DATA["day"] == min(mine, key=lambda d: abs(1 - mine[d] / base[d] - average))
    assert DATA["day"] not in json.loads((ROOT / "reports" / "held_out_days.json").read_text())["days"]
    assert len(DATA["swaps"]) == 3 and len(DATA["totals"]) == 8


def test_fr_01_a_swap_changes_nothing_before_its_decision():
    for n, swap in enumerate(DATA["swaps"]):
        key = "".join("1" if i == n else "0" for i in range(3))
        before = [i for i, t in enumerate(DATA["clock"]) if t <= swap["time"]]
        assert [DATA["delay_so_far"][key][i] for i in before] == [DATA["delay_so_far"]["000"][i] for i in before]
        assert all(dep >= swap["time"] for dep, _ in DATA["changed"][key].values())


@pytest.mark.skipif(not DB.exists(), reason="the prepared data is not on this computer")
def test_the_stored_file_can_be_rebuilt():
    from disruption_replay.demo_data import build
    assert json.loads(json.dumps(build())) == DATA


def test_demo_makes_no_call_and_says_what_it_is():
    assert not re.search(r"fetch\(|XMLHttpRequest|WebSocket|sendBeacon|https?://(?!www\.w3\.org)", SOURCE)
    assert "not an operational aviation tool" in SOURCE and "demo with sample data" in SOURCE
    assert "crew" in DATA["limits"]
    policy = json.loads((DEMO / "vercel.json").read_text())["headers"][0]["headers"]
    assert "connect-src 'none'" in next(h["value"] for h in policy if h["key"] == "Content-Security-Policy")


def test_saved_outlook_is_dated_and_complete():
    out = json.loads((DEMO / "src" / "outlook.json").read_text())
    assert out == json.loads((ROOT / "reports" / "outlook_saved.json").read_text())
    assert out["available"] and out["retrieved_utc"]
