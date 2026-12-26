"""Side study: winter storms at Portland (PDX) and Seattle (SEA), for all reporting airlines.

It compares past winter days by weather type, tests the comparison on winters it has not seen, and
writes a prediction for the storm of December 20, 2026. BTS had not published December 2026 when the
prediction was made. The study is separate from the scored swap test.

Run: python -m disruption_replay.winter           build the study and the prediction
     python -m disruption_replay.winter --score   compare the prediction with BTS once it is published
"""
import csv
import json
import sys
import urllib.parse
from collections import defaultdict
from statistics import mean, median

import duckdb

from .download import BTS, IEM, fetch
from .ingest import DB, RAW, ROOT, build_flights, load_airports, load_bts

AIRPORTS = ("PDX", "SEA")
WINTERS = [2021, 2022, 2023, 2024, 2025]        # November of this year to February of the next
STORM = "2026-12-20"
SNOW_HOURS, HEAVY_RAIN = 3, 1.0                 # set before any delay was read
FIRST_HOUR, LAST_HOUR = 5, 22
TURN = 40                                       # one short turnaround for every aircraft type
WINTER_DB = DB.parent / "winter.duckdb"
PREDICTION = ROOT / "reports" / "winter_prediction.json"
MEASURES = ("late_pct", "cancelled_pct", "delay_per_flight", "carried_minutes", "other_airports")


def months(winters=WINTERS):
    return [(y + (m < 11), m) for y in winters for m in (11, 12, 1, 2)]


def weather_days(path):
    """Summarize each local day from hourly and special reports."""
    days = defaultdict(lambda: {"rain": {}, "snow": set(), "low": set(), "hours": set()})
    with open(path) as f:
        for r in csv.DictReader(f):
            day, hour = days[r["valid"][:10]], int(r["valid"][11:13])
            day["hours"].add(hour)
            if r["p01i"]:
                day["rain"][hour] = max(day["rain"].get(hour, 0), float(r["p01i"]))
            if FIRST_HOUR <= hour <= LAST_HOUR:
                if "SN" in r["wxcodes"]:
                    day["snow"].add(hour)
                if r["vsby"] and float(r["vsby"]) < 1:
                    day["low"].add(hour)
    return {d: {"rain_inches": round(sum(x["rain"].values()), 2), "snow_hours": len(x["snow"]),
                "low_visibility_hours": len(x["low"]), "hours": len(x["hours"])} for d, x in days.items()}


def day_type(w):
    if w["snow_hours"] >= SNOW_HOURS:
        return "snow"
    return "heavy rain" if w["rain_inches"] >= HEAVY_RAIN else "ordinary"


def carried(legs, airport):
    """Delay that one aircraft carried to other airports after leaving `airport` late.

    legs: (origin, scheduled departure, arrival delay, arrival) in order. The count stops when
    the aircraft has caught up with its schedule.
    """
    minutes, places, active, ready = 0.0, set(), False, None
    for origin, sched, late, arrival in legs:
        inherited = 0.0 if ready is None else max(0.0, ready - sched)
        if origin == airport:
            active = late >= 15
        elif active:
            part = min(inherited, max(0.0, late))
            if part <= 0:
                active = False
            else:
                minutes += part
                places.add(origin)
        ready = arrival + TURN
    return minutes, places


def flight_days(con):
    """Measures for each airport and day."""
    out = {}
    for a, d, n, late, cancelled, delay in con.execute("""select origin, cast(flight_date as text), count(*),
        100.0 * count(*) filter (where dep_delay >= 15) / nullif(count(*) filter (where not cancelled), 0),
        100.0 * count(*) filter (where cancelled) / count(*), avg(greatest(dep_delay, 0)) filter (where not cancelled)
        from flights where origin in ('PDX', 'SEA') group by 1, 2""").fetchall():
        out[a, d] = {"flights": n, "late_pct": late or 0.0, "cancelled_pct": cancelled, "delay_per_flight": delay or 0.0,
                     "carried_minutes": 0.0, "other_airports": set()}
    chains = defaultdict(list)
    for tail, d, *leg in con.execute("""select carrier || tail, cast(flight_date as text), origin,
        date_diff('second', cast(flight_date as timestamp), crs_dep_utc) / 60.0, arr_delay,
        date_diff('second', cast(flight_date as timestamp), arr_utc) / 60.0
        from flights where tail is not null and not cancelled and arr_utc is not null order by 1, 2, dep_utc""").fetchall():
        chains[tail, d].append(leg)
    for (_, d), legs in chains.items():
        for a in AIRPORTS:
            if (a, d) in out and any(x[0] == a for x in legs):
                minutes, places = carried(legs, a)
                out[a, d]["carried_minutes"] += minutes
                out[a, d]["other_airports"] |= places
    for v in out.values():
        v["other_airports"] = len(v["other_airports"])
    return out


def load_flights(con, zips):
    con.execute("set timezone='UTC'")
    load_airports(con)
    con.execute("drop table if exists kept")
    for n, path in enumerate(zips):
        load_bts(con, [path], DB.parent / "tmp")
        build_flights(con)
        con.execute(("create table kept as " if not n else "insert into kept ") + """select * from flights f where exists (
            select 1 from flights g where g.flight_date = f.flight_date and g.carrier = f.carrier
            and (g.flight_id = f.flight_id or g.tail = f.tail) and (g.origin in ('PDX','SEA') or g.dest in ('PDX','SEA')))""")
        print("loaded", path.stem, flush=True)
    con.execute("create or replace table flights as select * from kept")
    con.execute("drop table kept")
    con.execute("drop table raw_flights")


def download():
    for y, m in months():
        path = RAW / "bts_winter" / f"{y}_{m:02}.zip"
        if not path.exists():
            fetch(BTS.format(y, m), path)
    spans = [(y, 11, 1, y + 1, 3, 1) for y in WINTERS] + [(2026, 12, 1, 2026, 12, 26)]
    for a in AIRPORTS:
        for y1, m1, d1, y2, m2, d2 in spans:
            path = RAW / "metar_winter" / f"{a}_{y1}_{m1}.csv"
            if not path.exists():
                fetch(IEM + "asos.py?" + urllib.parse.urlencode([
                    ("station", a), ("data", "wxcodes"), ("data", "vsby"), ("data", "p01i"), ("year1", y1), ("month1", m1),
                    ("day1", d1), ("year2", y2), ("month2", m2), ("day2", d2), ("tz", "America/Los_Angeles"),
                    ("format", "onlycomma"), ("missing", "empty"), ("report_type", 3), ("report_type", 4)]), path)


def spread(values):
    v = sorted(values)
    at = lambda q: v[round(q * (len(v) - 1))]
    return {"typical": round(median(v), 1), "low": round(at(0.1), 1), "high": round(at(0.9), 1)}


def winter_of(day):
    return int(day[:4]) - (int(day[5:7]) < 7)


def test_types(rows):
    """Predict each storm day from other winters. Compare with the typical day of the other winters."""
    out = {}
    for a in AIRPORTS:
        for kind in ("snow", "heavy rain"):
            mine = [r for r in rows if r["airport"] == a and r["type"] == kind]
            result = {"days": len(mine), "winters": len({winter_of(r["day"]) for r in mine})}
            for m in MEASURES:
                model, plain, inside = [], [], []
                for r in mine:
                    others = [x for x in rows if x["airport"] == a and winter_of(x["day"]) != winter_of(r["day"])]
                    same = [x[m] for x in others if x["type"] == kind]
                    if len(same) < 3:
                        continue
                    s = spread(same)
                    model.append(abs(s["typical"] - r[m]))
                    plain.append(abs(median(x[m] for x in others) - r[m]))
                    inside.append(s["low"] <= r[m] <= s["high"])
                if model:
                    result[m] = {"tested": len(model), "error": round(mean(model), 1), "error_typical_day": round(mean(plain), 1),
                                 "inside_range_pct": round(100 * mean(inside))}
            out[f"{a} {kind}"] = result
    return out


def build():
    download()
    con = duckdb.connect(str(WINTER_DB))
    load_flights(con, sorted((RAW / "bts_winter").glob("*.zip")))
    flights, rows = flight_days(con), []
    storm = {}
    for a in AIRPORTS:
        for y in WINTERS:
            for d, w in weather_days(RAW / "metar_winter" / f"{a}_{y}_11.csv").items():
                if (a, d) in flights and w["hours"] >= 20:
                    rows.append({"airport": a, "day": d, "type": day_type(w), **w, **{k: round(v, 2) for k, v in flights[a, d].items()}})
        storm[a] = weather_days(RAW / "metar_winter" / f"{a}_2026_12.csv")[STORM]
    rows.sort(key=lambda r: (r["airport"], r["day"]))
    with open(ROOT / "reports" / "winter_days.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    out = {"made_on": "2026-12-26", "storm_day": STORM, "past_days": len(rows), "airports": {}, "test": test_types(rows)}
    for a in AIRPORTS:
        kind = day_type(storm[a])
        same = [r for r in rows if r["airport"] == a and r["type"] == kind]
        usual = [r for r in rows if r["airport"] == a and r["type"] == "ordinary"]
        out["airports"][a] = {"weather": storm[a], "type": kind, "similar_days": len(same),
                              "prediction": {m: spread(r[m] for r in same) for m in MEASURES},
                              "ordinary_day": {m: round(median(r[m] for r in usual), 1) for m in MEASURES}}
    PREDICTION.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=1))


def score():
    path = RAW / "bts_winter_check" / "2026_12.zip"
    if not path.exists():
        fetch(BTS.format(2026, 12), path)
    con = duckdb.connect()
    load_flights(con, [path])
    real, guess = flight_days(con), json.loads(PREDICTION.read_text())
    for a, p in guess["airports"].items():
        print(a, p["type"])
        for m, s in p["prediction"].items():
            v = real[a, STORM][m]
            print(f"  {m}: predicted {s['typical']} ({s['low']} to {s['high']}), recorded {v:.1f}, inside range: {s['low'] <= v <= s['high']}")


if __name__ == "__main__":
    score() if "--score" in sys.argv else build()
