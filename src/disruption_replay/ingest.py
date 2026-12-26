"""Load BTS flights and the FAA registry into DuckDB.

All later times come from the scheduled departure in UTC plus the recorded
minutes. This avoids guessing the date of a local clock time after midnight.
"""
import csv
import io
import zipfile
from pathlib import Path

import airportsdata
import duckdb

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "prepared" / "audit.duckdb"

BTS_COLUMNS = [
    "FlightDate", "Reporting_Airline", "Tail_Number", "Flight_Number_Reporting_Airline",
    "Origin", "Dest", "CRSDepTime", "DepTime", "DepDelay", "CRSArrTime", "ArrTime", "ArrDelay",
    "Cancelled", "CancellationCode", "Diverted", "CRSElapsedTime", "ActualElapsedTime",
    "TaxiOut", "TaxiIn", "AirTime", "CarrierDelay", "WeatherDelay", "NASDelay",
    "SecurityDelay", "LateAircraftDelay", "DivReachedDest", "DivArrDelay",
]

FLIGHTS_SQL = """
create or replace table flights as
with typed as (
  select
    row_number() over (order by FlightDate, Reporting_Airline, Flight_Number_Reporting_Airline,
                       Origin, Dest, CRSDepTime, Tail_Number) as flight_id,
    cast(FlightDate as date) as flight_date,
    Reporting_Airline as carrier,
    -- One carrier omits the leading N of the registration.
    case when regexp_matches(trim(Tail_Number), '^[1-9]') then 'N' || trim(Tail_Number)
         else nullif(trim(Tail_Number), '') end as tail,
    Flight_Number_Reporting_Airline as flight_number,
    Origin as origin, Dest as dest,
    CRSDepTime as crs_dep_local, CRSArrTime as crs_arr_local,
    try_cast(DepDelay as double) as dep_delay,
    try_cast(ArrDelay as double) as arr_delay,
    try_cast(CRSElapsedTime as double) as crs_elapsed,
    try_cast(TaxiOut as double) as taxi_out,
    try_cast(TaxiIn as double) as taxi_in,
    try_cast(LateAircraftDelay as double) as late_aircraft_delay,
    try_cast(WeatherDelay as double) as weather_delay,
    cast(Cancelled as double) = 1 as cancelled,
    nullif(CancellationCode, '') as cancel_code,
    cast(Diverted as double) = 1 as diverted,
    coalesce(try_cast(DivReachedDest as double), 0) = 1 as div_reached,
    try_cast(DivArrDelay as double) as div_arr_delay
  from raw_flights
), timed as (
  select t.*, o.tz as origin_tz, d.tz as dest_tz,
    timezone(o.tz, cast(flight_date as timestamp)
      + to_minutes(cast(left(lpad(crs_dep_local, 4, '0'), 2) as int) * 60
      + cast(right(lpad(crs_dep_local, 4, '0'), 2) as int))) at time zone 'UTC' as crs_dep_utc
  from typed t
  left join airports o on o.iata = t.origin
  left join airports d on d.iata = t.dest
)
select *,
  crs_dep_utc + to_seconds(crs_elapsed * 60) as crs_arr_utc,
  crs_dep_utc + to_seconds(dep_delay * 60) as dep_utc,
  crs_dep_utc + to_seconds((crs_elapsed + arr_delay) * 60) as arr_utc
from timed
"""


def load_airports(con):
    rows = [(k, v["tz"], v["lat"], v["lon"], v["icao"]) for k, v in airportsdata.load("IATA").items()]
    con.execute("create or replace table airports(iata text, tz text, lat double, lon double, icao text)")
    # The airport package omits PBI (West Palm Beach), which BTS still uses.
    if not any(r[0] == "PBI" for r in rows):
        rows.append(("PBI", "America/New_York", 26.6832, -80.0956, "KPBI"))
    _bulk(con, rows)


def _bulk(con, rows):
    marks = ",".join(["(?,?,?,?,?)"] * 500)
    for i in range(0, len(rows), 500):
        part = rows[i:i + 500]
        sql = marks if len(part) == 500 else ",".join(["(?,?,?,?,?)"] * len(part))
        con.execute(f"insert into airports values {sql}", [x for r in part for x in r])


def build_flights(con):
    """Create the flights table from raw_flights and airports."""
    con.execute(FLIGHTS_SQL)


def load_bts(con, zips, work):
    """Load the needed columns as text. Return source and loaded row counts for each file."""
    work.mkdir(parents=True, exist_ok=True)
    cols = ", ".join(BTS_COLUMNS)
    con.execute(f"create or replace table raw_flights ({', '.join(c + ' text' for c in BTS_COLUMNS)})")
    counts = {}
    for path in sorted(zips):
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.endswith(".csv"))
            target = work / f"{path.stem}.csv"
            with z.open(name) as src, open(target, "wb") as dst:
                lines = 0
                while chunk := src.read(1 << 22):
                    lines += chunk.count(b"\n")
                    dst.write(chunk)
        before = con.execute("select count(*) from raw_flights").fetchone()[0]
        con.execute(f"insert into raw_flights select {cols} from read_csv(?, header=true, all_varchar=true)", [str(target)])
        after = con.execute("select count(*) from raw_flights").fetchone()[0]
        counts[path.stem] = {"source_rows": lines - 1, "loaded_rows": after - before}
        target.unlink()
    return counts


def registry_rows(z, name, tail, code, extra=None):
    """Read only the tail number, model code and one optional date. Owner fields are never stored."""
    with z.open(name) as f:
        reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", errors="replace"))
        head = [h.strip() for h in next(reader)]
        a, b = head.index(tail), head.index(code)
        c = head.index(extra) if extra else None
        for row in reader:
            if len(row) > b:
                yield "N" + row[a].strip(), row[b].strip(), row[c].strip() if c is not None and len(row) > c else None


def load_registry(con, path, work):
    """Keep tails that appear in the flights. Prefer the current registry over cancelled entries."""
    tails = {r[0] for r in con.execute("select distinct tail from flights where tail is not null").fetchall()}
    found = {}
    with zipfile.ZipFile(path) as z:
        with z.open("ACFTREF.txt") as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", errors="replace"))
            next(reader)
            ref = {r[0].strip(): (r[1].strip(), r[2].strip()) for r in reader if len(r) > 2}
        for t, code, _ in registry_rows(z, "MASTER.txt", "N-NUMBER", "MFR MDL CODE"):
            if t in tails:
                found[t] = (code, "current", None)
        for t, code, date in registry_rows(z, "DEREG.txt", "N-NUMBER", "MFR-MDL-CODE", "CANCEL-DATE"):
            if t in tails and (t not in found or (found[t][1] == "cancelled" and (date or "") > (found[t][2] or ""))):
                found[t] = (code, "cancelled", date)
    con.execute("create or replace table aircraft(tail text, mfr text, model text, source text)")
    for t in sorted(found):
        code, source, _ = found[t]
        mfr, model = ref.get(code, (None, None))
        con.execute("insert into aircraft values (?,?,?,?)", [t, mfr, model, source])


def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB))
    con.execute("set timezone='UTC'")
    load_airports(con)
    counts = load_bts(con, (RAW / "bts").glob("*.zip"), DB.parent / "tmp")
    build_flights(con)
    load_registry(con, RAW / "faa" / "registry.zip", DB.parent / "tmp")
    con.execute("create or replace table load_counts(file text, source_rows bigint, loaded_rows bigint)")
    for name, c in counts.items():
        con.execute("insert into load_counts values (?,?,?)", [name, c["source_rows"], c["loaded_rows"]])
        print(name, c)
    con.execute("drop table raw_flights")


if __name__ == "__main__":
    main()
