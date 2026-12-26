"""Weather outlook: the expected share of late departures for each hub and hour, from a day ahead forecast.

Run: python -m disruption_replay.outlook --train    fit on the training months and score once on the test year
     python -m disruption_replay.outlook            print the live outlook for the next 24 hours
The outlook never proposes a swap. It is a research demo and not an operational tool.
"""
import json
import math
import random
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

from .days import HUBS
from .ingest import DB, ROOT

FIELDS = ["temperature_2m", "precipitation", "snowfall", "cape", "weather_code", "wind_gusts_10m"]
TRAIN_END, TEST_START, TEST_END = "2025-09-30", "2025-10-01", "2026-09-30"
SMOOTH = 200                     # flights added at the hub average, so quiet hours do not get extreme rates
RIDGES = (1.0, 10.0, 100.0, 1000.0)
MODEL = ROOT / "reports" / "outlook_model.json"
RESULT = ROOT / "reports" / "gate5.json"
CACHE = DB.parent / "outlook_cache.json"
LIVE = "https://api.open-meteo.com/v1/forecast?"
CACHE_SECONDS, TIMEOUT_SECONDS, HOURS_AHEAD = 1800, 10, 24
ZONES = {"ATL": "America/New_York", "MSP": "America/Chicago", "DTW": "America/Detroit"}
WEATHER = ["thunder", "thunder_last_6h", "rain", "rain_last_6h", "snow", "snow_last_6h", "freezing_rain", "fog",
           "storm_energy", "gust", "hard_frost"]
CALENDAR = ["usual", *(f"hub_{h}" for h in HUBS), "sin1", "cos1", "sin2", "cos2",
            *(f"weekday_{d}" for d in range(7)), "traffic"]


def logit(p):
    return math.log(p / (1 - p))


def weather_features(hours, at):
    """Features for one hour. `hours` maps a UTC hour to its forecast. None means that data is missing."""
    now = hours.get(at)
    if now is None or any(now[f] is None for f in FIELDS):
        return None
    before = [h for h in (hours.get(at - timedelta(hours=k)) for k in range(1, 7)) if h]
    add = lambda f: sum(h[f] or 0 for h in before)
    code = now["weather_code"]
    return {"thunder": float(code >= 95), "thunder_last_6h": float(any((h["weather_code"] or 0) >= 95 for h in before)),
            "rain": math.log1p(now["precipitation"]), "rain_last_6h": math.log1p(add("precipitation")),
            "snow": math.log1p(now["snowfall"]), "snow_last_6h": math.log1p(add("snowfall")),
            "freezing_rain": float(code in (56, 57, 66, 67)), "fog": float(code in (45, 48)),
            "storm_energy": math.sqrt(max(0.0, now["cape"])) / 30, "gust": max(0.0, now["wind_gusts_10m"] - 40) / 20,
            "hard_frost": max(0.0, -5 - now["temperature_2m"]) / 10}


def calendar_features(tables, hub, day, hour):
    """Features that need no weather. The usual rate and traffic come from the training months only."""
    key, angle = f"{hub} {hour}", 2 * math.pi * day.timetuple().tm_yday / 365.25
    return {"usual": logit(tables["usual"].get(key, tables["hub"][hub])),
            **{f"hub_{h}": float(h == hub) for h in HUBS},
            "sin1": math.sin(angle), "cos1": math.cos(angle), "sin2": math.sin(2 * angle), "cos2": math.cos(2 * angle),
            **{f"weekday_{d}": float(d == day.weekday()) for d in range(7)},
            "traffic": tables["traffic"].get(f"{hub} {day.weekday()} {hour}", 0) / 50}


def make_tables(rows):
    """Usual late rate for each hub and hour, and usual traffic for each hub, weekday and hour."""
    flown, late, hub_n, hub_k, traffic = defaultdict(int), defaultdict(int), defaultdict(int), defaultdict(int), defaultdict(list)
    for r in rows:
        key = f"{r['hub']} {r['hour']}"
        flown[key] += r["flown"]
        late[key] += r["late"]
        hub_n[r["hub"]] += r["flown"]
        hub_k[r["hub"]] += r["late"]
        traffic[f"{r['hub']} {r['day'].weekday()} {r['hour']}"].append(r["scheduled"])
    hub = {h: hub_k[h] / hub_n[h] for h in sorted(hub_n)}
    return {"hub": hub, "usual": {k: (late[k] + SMOOTH * hub[k[:3]]) / (flown[k] + SMOOTH) for k in sorted(flown)},
            "traffic": {k: round(sum(v) / len(v), 1) for k, v in sorted(traffic.items())}}


def fit(X, flown, late, ridge):
    """Logistic regression on counts of late flights, with a ridge penalty. The first column is the constant."""
    w, penalty = np.zeros(X.shape[1]), np.full(X.shape[1], float(ridge))
    penalty[0] = 0
    for _ in range(100):
        p = 1 / (1 + np.exp(-X @ w))
        step = np.linalg.solve((X * (flown * p * (1 - p))[:, None]).T @ X + np.diag(penalty + 1e-9), X.T @ (late - flown * p) - penalty * w)
        w += step
        if np.abs(step).max() < 1e-8:
            break
    return w


def matrix(rows, names):
    return np.array([[1.0, *(r["x"][n] for n in names)] for r in rows])


def predict(model, x):
    z = model["weights"][0] + sum(w * x[n] for w, n in zip(model["weights"][1:], model["names"]))
    return 1 / (1 + math.exp(-z))


def brier(p, flown, late):
    """Mean squared error over single flights, where each flight is late (1) or not (0)."""
    return float((late * (1 - p) ** 2 + (flown - late) * p ** 2).sum() / flown.sum())


def choose_ridge(rows, names):
    """Pick the penalty on training months only. Each quarter of the training time is left out once."""
    days = sorted({r["day"] for r in rows})
    fold = {d: i * 4 // len(days) for i, d in enumerate(days)}
    f = np.array([fold[r["day"]] for r in rows])
    X, n, k = matrix(rows, names), *counts(rows)
    errors = {}
    for ridge in RIDGES:
        p = np.zeros(len(rows))
        for i in range(4):
            p[f == i] = 1 / (1 + np.exp(-X[f == i] @ fit(X[f != i], n[f != i], k[f != i], ridge)))
        errors[ridge] = brier(p, n, k)
    return min(errors, key=errors.get)


def counts(rows):
    return np.array([r["flown"] for r in rows], float), np.array([r["late"] for r in rows], float)


def load_rows(con):
    forecast = defaultdict(dict)
    for hub, at, *values in con.execute(f"select hub, valid_utc, {', '.join(FIELDS)} from forecast").fetchall():
        forecast[hub][at] = dict(zip(FIELDS, values))
    rows, dropped = [], 0
    for hub, day, hour, at, scheduled, flown, late in con.execute("""select hub, flight_date, hour, valid_utc, scheduled, flown, late
            from hours where flown > 0 order by flight_date, hub, hour""").fetchall():
        x = weather_features(forecast[hub], at)
        if x is None:
            dropped += 1
            continue
        rows.append({"hub": hub, "day": day, "hour": hour, "scheduled": scheduled, "flown": flown, "late": late, "x": x})
    return rows, dropped


def day_interval(rows, a, b, n, k, draws=5000):
    """Bootstrap 95 percent interval over days for the percent of error that `b` removes from `a`."""
    index = {d: i for i, d in enumerate(sorted({r["day"] for r in rows}))}
    at = np.array([index[r["day"]] for r in rows])
    error = lambda p: np.bincount(at, k * (1 - p) ** 2 + (n - k) * p ** 2, len(index))
    ea, eb, rng = error(a), error(b), random.Random(0)
    found = []
    for _ in range(draws):
        pick = np.array(rng.choices(range(len(index)), k=len(index)))
        found.append(100 * (1 - eb[pick].sum() / ea[pick].sum()))
    found.sort()
    return [round(found[int(0.025 * draws)], 2), round(found[int(0.975 * draws)], 2)]


def evaluate(rows, predictions):
    n, k = counts(rows)
    share, out = k / n, {}
    for name, p in predictions.items():
        out[name] = {"error_per_flight": round(brier(p, n, k), 5),
                     "mean_miss_points": round(float(100 * (n * np.abs(p - share)).sum() / n.sum()), 2)}
    return out


def risk_table(p, usual, n, k, edges=(0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 1.0)):
    """Group the hours by predicted share and show what happened."""
    out, low = [], 0.0
    for high in edges:
        m = (p >= low) & (p < high)
        if n[m].sum():
            out.append({"predicted": f"{low:.0%} to {high:.0%}", "hours": int(m.sum()), "flights": int(n[m].sum()),
                        "predicted_pct": round(float(100 * (n * p)[m].sum() / n[m].sum()), 1),
                        "usual_pct": round(float(100 * (n * usual)[m].sum() / n[m].sum()), 1),
                        "actual_pct": round(float(100 * k[m].sum() / n[m].sum()), 1)})
        low = high
    return out


def train():
    import duckdb

    from .outlook_data import OUTLOOK_DB
    if RESULT.exists():
        raise SystemExit("The outlook was already scored on the test year. The test year is used once.")
    rows, dropped = load_rows(duckdb.connect(str(OUTLOOK_DB), read_only=True))
    train_rows = [r for r in rows if str(r["day"]) <= TRAIN_END]
    test_rows = [r for r in rows if TEST_START <= str(r["day"]) <= TEST_END]
    tables = make_tables(train_rows)
    for r in rows:
        r["x"].update(calendar_features(tables, r["hub"], r["day"], r["hour"]))
    n, k = counts(train_rows)
    sets = {"outlook": CALENDAR + WEATHER, "calendar_only": CALENDAR, "thunderstorm_rule": ["usual", "thunder"]}
    models, p = {}, {}
    for name, names in sets.items():
        ridge = choose_ridge(train_rows, names)
        models[name] = {"names": names, "ridge": ridge, "weights": [float(w) for w in fit(matrix(train_rows, names), n, k, ridge)]}
        p[name] = np.array([predict(models[name], r["x"]) for r in test_rows])
    p["average_rate"] = np.array([tables["usual"].get(f"{r['hub']} {r['hour']}", tables["hub"][r["hub"]]) for r in test_rows])
    tn, tk = counts(test_rows)
    groups = {"hub": lambda r: r["hub"], "season": lambda r: "winter (Nov to Feb)" if r["day"].month in (11, 12, 1, 2)
              else "summer (Jun to Sep)" if 6 <= r["day"].month <= 9 else "spring and autumn"}
    parts = {}
    for g, key in groups.items():
        label = np.array([key(r) for r in test_rows])
        parts[g] = {v: {name: round(brier(q[label == v], tn[label == v], tk[label == v]), 5) for name, q in p.items()} for v in sorted(set(label))}
    out = {"train": [str(train_rows[0]["day"]), TRAIN_END], "test": [TEST_START, TEST_END],
           "hours_without_forecast": dropped, "train_hours": len(train_rows), "test_hours": len(test_rows),
           "test_days": len({r["day"] for r in test_rows}), "test_flights": int(tn.sum()), "test_late_pct": round(100 * tk.sum() / tn.sum(), 2),
           "train_late_pct": round(100 * k.sum() / n.sum(), 2), "methods": evaluate(test_rows, p),
           "outlook_error_removed_pct": {b: {"value": round(100 * (1 - brier(p["outlook"], tn, tk) / brier(p[b], tn, tk)), 2),
                                             "interval": day_interval(test_rows, p[b], p["outlook"], tn, tk)}
                                         for b in ("average_rate", "thunderstorm_rule", "calendar_only")},
           "by_group": parts, "risk_table": risk_table(p["outlook"], p["average_rate"], tn, tk),
           "ridge": {m: v["ridge"] for m, v in models.items()}}
    MODEL.write_text(json.dumps({**models["outlook"], "tables": tables, "trained_on": out["train"],
                                 "accuracy": {"tested_on": out["test"], "mean_miss_points": out["methods"]["outlook"]["mean_miss_points"],
                                              "average_rate_miss_points": out["methods"]["average_rate"]["mean_miss_points"],
                                              "error_removed_pct": out["outlook_error_removed_pct"]["average_rate"]}}, indent=1) + "\n")
    RESULT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out))


def live_url():
    return LIVE + urllib.parse.urlencode({"latitude": ",".join(str(h[1]) for h in HUBS.values()),
                                          "longitude": ",".join(str(h[2]) for h in HUBS.values()), "timezone": "GMT",
                                          "past_days": 1, "forecast_days": 3, "hourly": ",".join(FIELDS)})


def request(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "weather-outlook-demo"}), timeout=TIMEOUT_SECONDS) as r:
        return json.loads(r.read())


def read_forecast(now, cache=CACHE, get=request):
    """Return (retrieved time, answer). Reuse an answer for 30 minutes."""
    try:
        saved = json.loads(cache.read_text())
        if 0 <= now.timestamp() - saved["at"] < CACHE_SECONDS:
            return saved["at"], saved["answer"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    answer = get(live_url())
    build_hours(answer)                      # a broken answer must not enter the cache
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"at": now.timestamp(), "answer": answer}))
    return now.timestamp(), answer


def build_hours(answer):
    if not isinstance(answer, list) or len(answer) != len(HUBS):
        raise ValueError("unexpected answer")
    out = {}
    for hub, a in zip(HUBS, answer):
        h = a["hourly"]
        out[hub] = {datetime.fromisoformat(t): dict(zip(FIELDS, v)) for t, *v in zip(h["time"], *(h[f] for f in FIELDS), strict=True)}
    return out


def live_outlook(now=None, model=None, cache=CACHE, get=request):
    """The outlook for the next 24 hours, or a plain statement that the data is unavailable."""
    now = now or datetime.now(timezone.utc)
    model = model or json.loads(MODEL.read_text())
    base = {"asked_utc": now.isoformat(timespec="seconds"), "accuracy": model["accuracy"],
            "source": "Weather data by Open-Meteo.com (CC BY 4.0)", "notice": "Research demo. Not for operational use."}
    try:
        at, answer = read_forecast(now, cache, get)
        forecast = build_hours(answer)
        first, hours = now.replace(tzinfo=None, minute=0, second=0, microsecond=0), []
        for hub in HUBS:
            for i in range(HOURS_AHEAD):
                utc = first + timedelta(hours=i)
                local = utc.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(ZONES[hub]))
                key = f"{hub} {local.weekday()} {local.hour}"
                if model["tables"]["traffic"].get(key, 0) < 5:
                    continue                 # too few departures in this hour to state a share
                x = weather_features(forecast[hub], utc)
                if x is None:
                    raise ValueError("the forecast has missing hours")
                x.update(calendar_features(model["tables"], hub, local.date(), local.hour))
                hours.append({"hub": hub, "utc": utc.isoformat(), "local": local.strftime("%Y-%m-%d %H:00"),
                              "late_pct": round(100 * predict(model, x)), "usual_pct": round(100 * model["tables"]["usual"][f"{hub} {local.hour}"]),
                              "thunder": bool(x["thunder"]), "snow_cm": forecast[hub][utc]["snowfall"], "rain_mm": forecast[hub][utc]["precipitation"]})
    except Exception as error:               # every failure must show as unavailable, never as a normal result
        return {**base, "available": False, "message": "The weather outlook is unavailable now.", "reason": type(error).__name__}
    return {**base, "available": True, "retrieved_utc": datetime.fromtimestamp(at, timezone.utc).isoformat(timespec="seconds"), "hours": hours}


def show(out):
    if not out["available"]:
        print(out["message"], f"({out['reason']})")
        return
    print(f"Forecast retrieved {out['retrieved_utc']}. {out['source']}. {out['notice']}")
    a = out["accuracy"]
    print(f"On past days the outlook missed the hourly share by {a['mean_miss_points']} points on average. The average rate missed by {a['average_rate_miss_points']}.")
    for h in out["hours"]:
        print(f"  {h['hub']} {h['local']}  late {h['late_pct']}%  usual {h['usual_pct']}%  rain {h['rain_mm']} mm  snow {h['snow_cm']} cm{'  thunderstorm' if h['thunder'] else ''}")


if __name__ == "__main__":
    train() if "--train" in sys.argv else show(live_outlook())
