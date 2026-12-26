import json
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pytest

from disruption_replay import outlook as o
from disruption_replay.days import HUBS

NOW = datetime(2026, 12, 26, 18, 20, tzinfo=timezone.utc)
CALM = {"temperature_2m": 5, "precipitation": 0, "snowfall": 0, "cape": 0, "weather_code": 0, "wind_gusts_10m": 10}


def answer(missing=None):
    times = [datetime(2026, 12, 25) + timedelta(hours=i) for i in range(96)]
    hourly = {"time": [t.isoformat(timespec="minutes") for t in times], **{f: [CALM[f]] * 96 for f in o.FIELDS}}
    if missing:
        hourly[missing] = [None] * 96
    return [{"hourly": hourly} for _ in HUBS]


@pytest.fixture
def model():
    keys = [(h, d, hour) for h in HUBS for d in range(7) for hour in range(24)]
    tables = {"hub": dict.fromkeys(HUBS, 0.2), "usual": {f"{h} {hour}": 0.2 for h, _, hour in keys},
              "traffic": {f"{h} {d} {hour}": 30 if 6 <= hour <= 21 else 1 for h, d, hour in keys}}
    names = o.CALENDAR + o.WEATHER
    return {"names": names, "weights": [0.0, 1.0, *[0.0] * (len(names) - 1)], "tables": tables,
            "accuracy": {"mean_miss_points": 9, "average_rate_miss_points": 10}}


def test_fr_09_outlook_gives_a_risk_for_each_hub_and_hour_and_no_swap(model, tmp_path):
    out = o.live_outlook(NOW, model, tmp_path / "c.json", lambda url: answer())
    assert out["available"] and {h["hub"] for h in out["hours"]} == set(HUBS)
    assert all(h["late_pct"] == 20 for h in out["hours"]) and "swap" not in json.dumps(out)


def test_fr_10_outlook_shows_retrieval_time_and_accuracy(model, tmp_path):
    out = o.live_outlook(NOW, model, tmp_path / "c.json", lambda url: answer())
    assert out["retrieved_utc"].startswith("2026-12-26T18:20") and out["accuracy"]["mean_miss_points"] == 9


def failing(error):
    def get(url):
        raise error
    return get


@pytest.mark.parametrize("get", [failing(TimeoutError()), failing(OSError("down")), lambda url: {"error": True}, lambda url: [],
                                 lambda url: answer("precipitation"), lambda url: [{"hourly": {}}] * 3])
def test_fr_10_every_failure_says_unavailable(model, tmp_path, get):
    out = o.live_outlook(NOW, model, tmp_path / "c.json", get)
    assert out["available"] is False and "unavailable" in out["message"] and "hours" not in out


def test_answers_are_cached_for_thirty_minutes_and_an_old_answer_is_never_shown_as_new(model, tmp_path):
    calls, cache = [], tmp_path / "c.json"

    def get(url):
        calls.append(url)
        return answer()
    o.live_outlook(NOW, model, cache, get)
    later = o.live_outlook(NOW + timedelta(minutes=29), model, cache, failing(OSError()))
    assert len(calls) == 1 and later["retrieved_utc"].startswith("2026-12-26T18:20")
    assert o.live_outlook(NOW + timedelta(minutes=31), model, cache, failing(OSError()))["available"] is False


def test_request_has_a_timeout(monkeypatch):
    seen = {}

    def urlopen(request, timeout):
        seen["timeout"] = timeout
        raise TimeoutError
    monkeypatch.setattr(o.urllib.request, "urlopen", urlopen)
    with pytest.raises(TimeoutError):
        o.request("https://example.test")
    assert seen["timeout"] == o.TIMEOUT_SECONDS


def test_weather_features_use_only_the_hour_and_the_six_before(model):
    at = datetime(2026, 7, 1, 18)
    hours = {at + timedelta(hours=i): dict(CALM) for i in range(-8, 9)}
    for i in (-7, 1):
        hours[at + timedelta(hours=i)]["weather_code"] = 95
    x = o.weather_features(hours, at)
    assert (x["thunder"], x["thunder_last_6h"]) == (0, 0)
    hours[at - timedelta(hours=6)]["weather_code"] = 95
    assert o.weather_features(hours, at)["thunder_last_6h"] == 1


def test_fit_recovers_known_rates():
    X = np.array([[1.0, 0.0], [1.0, 1.0]])
    w = o.fit(X, np.array([1000.0, 1000.0]), np.array([200.0, 500.0]), 0)
    p = 1 / (1 + np.exp(-X @ w))
    assert p == pytest.approx([0.2, 0.5], abs=1e-6)


def test_usual_rate_moves_quiet_hours_toward_the_hub_average():
    row = lambda hour, n, k: {"hub": "ATL", "day": date(2025, 1, 1), "hour": hour, "scheduled": n, "flown": n, "late": k}
    t = o.make_tables([row(3, 1, 1), row(12, 10000, 2000)])
    assert t["usual"]["ATL 3"] < 0.21 and t["usual"]["ATL 12"] == pytest.approx(0.2, abs=0.001)


def test_ac_05_the_test_year_starts_after_training_ends():
    assert o.TRAIN_END < o.TEST_START < o.TEST_END
