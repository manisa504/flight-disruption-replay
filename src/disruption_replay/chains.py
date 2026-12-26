"""Rebuild the daily chain of flights for each aircraft."""

LINKS_SQL = """
create or replace table links as
select flight_id, tail, carrier, flight_date, origin, dest, diverted, dep_utc, arr_utc,
  lag(dest) over w as prev_dest,
  lag(diverted) over w as prev_diverted,
  lag(arr_utc) over w as prev_arr_utc,
  lag(flight_id) over w as prev_flight_id
from flights
where tail is not null and not cancelled
window w as (partition by carrier, tail, flight_date order by coalesce(dep_utc, crs_dep_utc), flight_id)
"""

# A diversion explains a gap, so it has its own status. Otherwise a chain breaks when the
# aircraft appears at another airport or leaves before it arrived.
CHAINS_SQL = """
create or replace table chains as
select carrier, tail, flight_date, count(*) as flights,
  bool_or(diverted) as has_diversion,
  count(*) filter (where not coalesce(prev_diverted, false) and prev_dest <> origin) as airport_breaks,
  count(*) filter (where not coalesce(prev_diverted, false) and prev_arr_utc > dep_utc) as time_breaks,
  bool_or(not diverted and (dep_utc is null or arr_utc is null)) as missing_time,
  case
    when bool_or(diverted) then 'diverted'
    when count(*) filter (where prev_dest <> origin) > 0 then 'airport break'
    when count(*) filter (where prev_arr_utc > dep_utc) > 0 then 'time break'
    when bool_or(dep_utc is null or arr_utc is null) then 'missing time'
    else 'clean'
  end as status
from links group by all
"""


def build_chains(con):
    con.execute(LINKS_SQL)
    con.execute(CHAINS_SQL)
