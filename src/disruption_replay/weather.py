"""Load observed weather and past forecasts, and hide forecasts that were not yet issued."""
import json
from datetime import datetime, timedelta


def load_weather(con, raw, hubs):
    con.execute("""create or replace table metar as
      select station as hub, cast(valid as timestamp) as observed_utc, coalesce(wxcodes, '') as wx,
        try_cast(vsby as double) as visibility, try_cast(gust as double) as gust
      from read_csv(?, header=true, all_varchar=true, union_by_name=true)""", [[str(raw / "metar" / f"{h}.csv") for h in hubs]])
    con.execute("""create or replace table taf as
      select right(station, 3) as hub, cast(valid as timestamp) as issued_utc, cast(fx_valid as timestamp) as from_utc,
        try_cast(nullif(fx_valid_end, '') as timestamp) as end_utc, is_tempo = 'True' as is_tempo,
        presentwx as wx, try_cast(visibility as double) as visibility, try_cast(gust as double) as gust,
        product_id, is_amendment = 'True' as is_amendment
      from read_csv(?, header=true, all_varchar=true, union_by_name=true)""", [[str(raw / "taf" / f"{h}.csv") for h in hubs]])
    con.execute("""create or replace table outlook_forecast(hub text, valid_utc timestamp, weather_code int,
      precipitation double, cape double, gust double, cloud_low double)""")
    for hub in hubs:
        h = json.loads((raw / "openmeteo" / f"{hub}.json").read_text())["hourly"]
        fields = ["weather_code", "precipitation", "cape", "wind_gusts_10m", "cloud_cover_low"]
        rows = zip(h["time"], *(h[f"{f}_previous_day1"] for f in fields))
        con.executemany("insert into outlook_forecast values (?,?,?,?,?,?,?)", [(hub, *r) for r in rows])


def visible_forecast(con, hub, at_utc):
    """Return the lines of the newest forecast that was issued at or before the chosen time."""
    return con.execute("""select issued_utc, from_utc, end_utc, is_tempo, wx, visibility, gust from taf
      where hub = $hub and issued_utc = (select max(issued_utc) from taf where hub = $hub and issued_utc <= $at)
      order by from_utc, is_tempo""", {"hub": hub, "at": at_utc}).fetchall()


def storm_periods(lines):
    """Turn forecast lines into (start, end) times with a thunderstorm at or near the airport."""
    main = sorted({r[1] for r in lines if r[2] is None})
    out = []
    for _, start, end, _, wx, _, _ in lines:
        if "TS" in (wx or ""):
            later = [m for m in main if m > start]
            out.append((start, end or (later[0] if later else start + timedelta(hours=6))))
    return sorted(set(out))


def storm_minutes(con, hubs, date, now):
    """Visible storm periods for each hub, in minutes after 00:00 UTC on the service date."""
    zero = datetime.fromisoformat(date)
    minutes = lambda t: (t - zero).total_seconds() / 60
    return {h: [(minutes(a), minutes(b)) for a, b in
                storm_periods(visible_forecast(con, h, zero + timedelta(minutes=now)))] for h in hubs}
