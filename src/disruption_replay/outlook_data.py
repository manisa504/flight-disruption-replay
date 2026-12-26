"""Build one table for the weather outlook: each hub and hour, with its departures and day ahead forecast.

Run: python -m disruption_replay.outlook_data
"""
import json
import shutil
import urllib.parse

import duckdb

from .days import HUBS
from .download import BTS, OPEN_METEO, fetch
from .ingest import DB, RAW, build_flights, load_airports, load_bts

FIELDS = ["temperature_2m", "precipitation", "snowfall", "cape", "weather_code", "wind_gusts_10m"]
MONTHS = [(y, m) for y in (2024, 2025, 2026) for m in range(1, 13) if (y, m) <= (2026, 9)]
SPANS = [("2023-12-31", "2024-12-31"), ("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-10-02")]
OUTLOOK_DB = DB.parent / "outlook.duckdb"


def bts_path(y, m):
    """Reuse a file that an earlier step downloaded."""
    for path in (RAW / "bts" / f"{y}_{m}.zip", RAW / "bts_winter" / f"{y}_{m:02}.zip"):
        if path.exists():
            return path
    return RAW / "bts_year" / f"{y}_{m:02}.zip"


def weather_url(hub, start, end):
    _, lat, lon = HUBS[hub]
    return OPEN_METEO + urllib.parse.urlencode({"latitude": lat, "longitude": lon, "timezone": "GMT", "start_date": start,
                                                "end_date": end, "hourly": ",".join(f"{f}_previous_day1" for f in FIELDS)})


def download():
    for hub in HUBS:
        for start, end in SPANS:
            path = RAW / "openmeteo_year" / f"{hub}_{start[:4]}.json"
            if not path.exists():
                fetch(weather_url(hub, start, end), path)
    for y, m in MONTHS:
        path = bts_path(y, m)
        if not path.exists():
            fetch(BTS.format(y, m), path)
            print("downloaded", path.name, flush=True)


def load_hours(con):
    con.execute("set timezone='UTC'")
    load_airports(con)
    con.execute("""create or replace table hours(hub text, flight_date date, hour int, valid_utc timestamp,
        scheduled int, flown int, late int, cancelled int)""")
    for y, m in MONTHS:
        # A copy with one name pattern keeps the loader unchanged.
        load_bts(con, [bts_path(y, m)], DB.parent / "tmp_outlook")
        build_flights(con)
        con.execute("""insert into hours select origin, flight_date, cast(left(crs_dep_local, 2) as int),
            date_trunc('hour', min(crs_dep_utc)), count(*), count(dep_delay) filter (where not cancelled),
            count(*) filter (where not cancelled and dep_delay >= 15), count(*) filter (where cancelled)
            from flights where list_contains(?, origin) and crs_dep_utc is not null group by 1, 2, 3""", [list(HUBS)])
        print("loaded", y, m, flush=True)
    con.execute("drop table raw_flights")
    con.execute("drop table flights")
    con.execute(f"create or replace table forecast(hub text, valid_utc timestamp, {', '.join(f + ' double' for f in FIELDS)})")
    for hub in HUBS:
        for start, _ in SPANS:
            h = json.loads((RAW / "openmeteo_year" / f"{hub}_{start[:4]}.json").read_text())["hourly"]
            rows = zip(h["time"], *(h[f"{f}_previous_day1"] for f in FIELDS))
            con.executemany(f"insert into forecast values ({','.join('?' * (len(FIELDS) + 2))})", [(hub, *r) for r in rows])


def main():
    download()
    con = duckdb.connect(str(OUTLOOK_DB))
    load_hours(con)
    shutil.rmtree(DB.parent / "tmp_outlook", ignore_errors=True)
    print(con.execute("select hub, count(*), sum(scheduled), sum(late), min(flight_date), max(flight_date) from hours group by 1").fetchall())
    print(con.execute("select hub, count(*), count(weather_code), count(distinct valid_utc) from forecast group by 1").fetchall())


if __name__ == "__main__":
    main()
