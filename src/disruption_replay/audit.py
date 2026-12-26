"""Gate 0 audit. Writes reports/gate0.json, reports/aircraft_types.csv and reports/days.csv.

Run: python -m disruption_replay.audit
"""
import csv
import json
from datetime import date

import duckdb

from .chains import build_chains
from .days import CARRIER, FIRST_DAY, HUBS, LAST_DAY, build_hub_days, split
from .ingest import DB, RAW, ROOT
from .types import model_group
from .weather import load_weather

REPORTS = ROOT / "reports"


def rows(con, sql, params=None):
    cur = con.execute(sql, params or [])
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def add_type_groups(con):
    pairs = con.execute("select distinct mfr, model from aircraft order by 1, 2").fetchall()
    con.execute("create or replace table type_groups(mfr text, model text, model_group text)")
    con.executemany("insert into type_groups values (?,?,?)", [(m, d, model_group(d)) for m, d in pairs])
    con.execute("""create or replace table fleet as select tail, a.mfr, a.model, model_group, source
      from aircraft a left join type_groups g on g.model is not distinct from a.model and g.mfr is not distinct from a.mfr""")
    used = rows(con, """select mfr, model, model_group, count(distinct tail) as tails from fleet
      where tail in (select tail from flights where carrier = ?) group by all order by model_group, model, mfr""", [CARRIER])
    with open(REPORTS / "aircraft_types.csv", "w", newline="") as f:
        w = csv.DictWriter(f, used[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(used)
    return rows(con, """select model_group, count(distinct tail) as tails from fleet
      where tail in (select tail from flights where carrier = ?) group by all order by tails desc, model_group""", [CARRIER])


def main():
    con = duckdb.connect(str(DB))
    con.execute("set timezone='UTC'")
    build_chains(con)
    load_weather(con, RAW, HUBS)
    build_hub_days(con)
    out = {"months": rows(con, "select * from load_counts order by file"), "carrier": CARRIER, "hubs": list(HUBS)}
    out["fleet"] = add_type_groups(con)
    out["time_check"] = rows(con, """select count(*) as flights, count(*) filter (where origin_tz is null or dest_tz is null) as no_time_zone,
      round(avg((strftime(timezone(dest_tz, crs_arr_utc at time zone 'UTC'), '%H%M')
        = replace(lpad(crs_arr_local, 4, '0'), '2400', '0000'))::int), 6) as arrival_clock_match from flights""")[0]
    out["missing_tail"] = rows(con, """select cancelled, count(*) as flights, count(*) filter (where tail is null) as missing,
      round(100.0 * count(*) filter (where tail is null) / count(*), 2) as missing_pct from flights group by 1 order by 1""")
    out["registry"] = rows(con, """select count(distinct f.tail) as tails, count(distinct f.tail) filter (where a.model is not null) as matched,
      count(distinct f.tail) filter (where a.source = 'cancelled') as from_cancelled_registry
      from flights f left join aircraft a using (tail) where f.tail is not null""")[0]
    out["carriers"] = rows(con, """
      with f as (select carrier, count(*) as flights, round(100 * avg(cancelled::int), 2) as cancelled_pct,
          count(*) filter (where tail is null) as missing_tail,
          round(100.0 * count(*) filter (where a.model is not null) / count(tail), 2) as typed_pct
        from flights left join aircraft a using (tail) group by 1),
      c as (select carrier, count(*) as chains, round(100 * avg((status = 'clean' and a.model is not null)::int), 2) as usable_pct,
          round(100 * avg((status = 'airport break')::int), 2) as airport_break_pct,
          round(100 * avg((status = 'time break')::int), 2) as time_break_pct,
          round(100 * avg((status = 'diverted')::int), 2) as diverted_pct,
          round(100 * avg((status = 'missing time')::int), 2) as missing_time_pct,
          round(avg(flights), 2) as flights_per_chain
        from chains left join aircraft a using (tail) group by 1),
      h as (select carrier, list({'hub': origin, 'departures': n} order by n desc, origin)[1:3] as top_hubs from
          (select carrier, origin, count(*) as n from flights group by 1, 2) group by 1)
      select * from f join c using (carrier) join h using (carrier) order by flights desc""")
    out["chain_status"] = rows(con, "select status, count(*) as chains from chains group by 1 order by 2 desc")
    out["chosen_chains"] = rows(con, """select count(*) as chains, count(*) filter (where status = 'clean' and f.model_group is not null) as usable,
      sum(flights) as flown, sum(flights) filter (where status = 'clean' and f.model_group is not null) as flown_in_usable
      from chains left join fleet f using (tail) where carrier = ?""", [CARRIER])[0]
    out["chains_by_day_type"] = rows(con, """select case when storm then 'storm' when normal then 'normal' else 'other' end as day_type,
      count(*) as chains, round(100 * avg((c.status = 'clean' and f.model_group is not null)::int), 2) as usable_pct
      from chains c join day_types d on d.day = c.flight_date left join fleet f using (tail) where carrier = ? group by 1 order by 1""", [CARRIER])
    span = f"between '{FIRST_DAY}' and '{LAST_DAY}'"
    n_days = (date.fromisoformat(LAST_DAY) - date.fromisoformat(FIRST_DAY)).days + 1
    out["weather"] = rows(con, f"""
      with m as (select hub, count(distinct date_trunc('hour', observed_utc)) as h from metar where cast(observed_utc as date) {span} group by 1),
      t as (select hub, count(distinct issued_utc) as issues, max(gap) as gap from
        (select hub, issued_utc, date_diff('minute', lag(issued_utc) over (partition by hub order by issued_utc), issued_utc) / 60.0 as gap
         from (select distinct hub, issued_utc from taf where cast(issued_utc as date) {span})) group by 1),
      o as (select hub, count(*) as h from outlook_forecast where weather_code is not null and cast(valid_utc as date) {span} group by 1)
      select m.hub, m.h as observed_hours, {n_days} * 24 as expected_hours, t.issues as forecasts_issued,
        round(t.gap, 1) as longest_forecast_gap_hours, o.h as day_ahead_hours from m join t using (hub) join o using (hub) order by 1""")
    where = f"where day {span}"
    storm = [str(r[0]) for r in con.execute(f"select day from day_types {where} and storm order by day").fetchall()]
    normal = [str(r[0]) for r in con.execute(f"select day from day_types {where} and normal order by day").fetchall()]
    development, held_out = split(storm)
    out["days"] = {"storm": len(storm), "normal": len(normal), "other": n_days - len(storm) - len(normal),
                   "normal_days": normal, "proposed_development": sorted(development), "proposed_held_out": sorted(held_out)}
    out["hub_storm_days"] = rows(con, f"select hub, count(*) filter (where is_storm) as storm_days from hub_days {where} group by 1 order by 1")
    con.execute(f"""copy (select hub, day, storm_hours, departures, exposed, round(exposed_share, 3) as exposed_share, min_visibility,
      max_gust, is_storm, is_normal from hub_days {where} order by day, hub) to '{REPORTS / "days.csv"}' (header)""")
    out["traces"] = traces(con)
    (REPORTS / "gate0.json").write_text(json.dumps(out, indent=2, default=str) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("traces", "fleet")}, indent=1, default=str))


def traces(con):
    """Five aircraft days picked by hash: three clean, one airport break, one diversion."""
    picks = []
    for status, n in [("clean", 3), ("airport break", 1), ("diverted", 1)]:
        picks += con.execute("""select tail, flight_date, status from chains where carrier = ? and status = ? and flights >= 3
          order by md5(tail || flight_date) limit ?""", [CARRIER, status, n]).fetchall()
    return [{"tail": t, "date": str(d), "status": s, "flights": rows(con, """select flight_number, origin, dest,
        crs_dep_local, dep_delay, arr_delay, diverted, dep_utc, arr_utc from flights
        where carrier = ? and tail = ? and flight_date = ? and not cancelled order by coalesce(dep_utc, crs_dep_utc)""", [CARRIER, t, d])}
        for t, d, s in picks]


if __name__ == "__main__":
    main()
