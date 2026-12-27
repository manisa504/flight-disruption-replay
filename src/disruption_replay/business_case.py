"""How much delay comes from late aircraft, in the federal records of June to September 2026.

Run: python -m disruption_replay.business_case
BTS gives causes only for flights that arrive at least 15 minutes late. Their cause minutes add up to the arrival delay.
"""
import json

import duckdb

from .days import CARRIER
from .ingest import DB, ROOT

OUT = ROOT / "reports" / "business_case.json"
SQL = """select count(*) filter (where not cancelled), count(*) filter (where cancelled),
  count(*) filter (where arr_delay >= 15), sum(arr_delay) filter (where arr_delay >= 15 and late_aircraft_delay is not null),
  sum(late_aircraft_delay), sum(weather_delay), count(*) filter (where late_aircraft_delay > 0)
  from flights where ? in ('all', carrier)"""


def measure(con, carrier="all"):
    flown, cancelled, late, minutes, aircraft, weather, touched = con.execute(SQL, [carrier]).fetchone()
    return {"flown_flights": flown, "cancelled_flights": cancelled, "late_arrivals": late, "late_arrivals_pct": round(100 * late / flown, 1),
            "delay_minutes_with_a_cause": round(minutes), "late_aircraft_minutes": round(aircraft),
            "late_aircraft_pct": round(100 * aircraft / minutes, 1), "weather_pct": round(100 * weather / minutes, 1), "flights_delayed_by_late_aircraft": touched}


def main():
    con = duckdb.connect(str(DB), read_only=True)
    first, last = con.execute("select min(flight_date), max(flight_date) from flights").fetchone()
    out = {"source": "Bureau of Transportation Statistics, Reporting Carrier On Time Performance", "from": str(first), "to": str(last),
           "all_reporting_airlines": measure(con), CARRIER: measure(con, CARRIER)}
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
