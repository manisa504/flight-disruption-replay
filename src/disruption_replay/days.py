"""Choose storm days and normal days from observed weather and the schedule only.

The rule never reads a delay, a cancellation or a result, so it cannot favor a method.
The thresholds were written before the days were counted.
"""
import hashlib

CARRIER = "DL"
HUBS = {  # ICAO code, latitude, longitude
    "ATL": ("KATL", 33.6367, -84.4281),
    "MSP": ("KMSP", 44.8820, -93.2218),
    "DTW": ("KDTW", 42.2124, -83.3534),
}
FIRST_DAY, LAST_DAY = "2026-06-01", "2026-09-30"
STORM_HOURS = 2          # local hours with a thunderstorm report at one hub
STORM_SHARE = 0.10       # share of that hub's scheduled departures in those hours
FIRST_HOUR, LAST_HOUR = 6, 21
NORMAL_VISIBILITY = 3.0  # miles
NORMAL_GUST = 25.0       # knots
SEED = "disruption-replay-v1"
DEVELOPMENT_DAYS, HELD_OUT_DAYS = 10, 20

HUB_DAYS_SQL = """
create or replace table hub_days as
with hours as (
  select m.hub, date_trunc('hour', timezone(a.tz, m.observed_utc at time zone 'UTC')) as local_hour,
    bool_or(m.wx like '%TS%') as storm, min(m.visibility) as visibility, max(m.gust) as gust
  from metar m join airports a on a.iata = m.hub group by all
), weather as (
  select hub, local_hour, storm, visibility, gust from hours
  where hour(local_hour) between $first and $last
), schedule as (
  select origin as hub, date_trunc('hour', timezone(origin_tz, crs_dep_utc at time zone 'UTC')) as local_hour, count(*) as departures
  from flights where carrier = $carrier and list_contains($hubs, origin) group by all
), totals as (
  select hub, cast(local_hour as date) as day, sum(departures) as departures from schedule group by all
), days as (
  select w.hub, cast(w.local_hour as date) as day, count(*) as weather_hours,
    count(*) filter (where storm) as storm_hours,
    coalesce(sum(s.departures) filter (where storm), 0) as exposed,
    min(visibility) as min_visibility, coalesce(max(gust), 0) as max_gust
  from weather w left join schedule s using (hub, local_hour) group by all
)
select d.*, t.departures, exposed / t.departures as exposed_share,
  storm_hours >= $hours and exposed / t.departures >= $share as is_storm,
  storm_hours = 0 and min_visibility >= $visibility and max_gust < $gust as is_normal
from days d join totals t using (hub, day)
"""


def build_hub_days(con, carrier=CARRIER, hubs=tuple(HUBS)):
    con.execute(HUB_DAYS_SQL, {
        "carrier": carrier, "hubs": list(hubs), "first": FIRST_HOUR, "last": LAST_HOUR, "hours": STORM_HOURS,
        "share": STORM_SHARE, "visibility": NORMAL_VISIBILITY, "gust": NORMAL_GUST})
    con.execute("""create or replace table day_types as select day,
      bool_or(is_storm) as storm, bool_and(is_normal) and count(*) = $n as normal,
      list(hub order by hub) filter (where is_storm) as storm_hubs from hub_days group by day""", {"n": len(hubs)})


def shuffled(days):
    """Order days by a hash of a fixed seed, so nobody can pick them by hand."""
    return sorted(days, key=lambda d: hashlib.sha256(f"{SEED}:{d}".encode()).hexdigest())


def split(days):
    """Return development days and held out days in the fixed order."""
    order = shuffled(days)
    return order[:DEVELOPMENT_DAYS], order[DEVELOPMENT_DAYS:DEVELOPMENT_DAYS + HELD_OUT_DAYS]
