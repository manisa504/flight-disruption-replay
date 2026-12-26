"""Chain and time tests on invented flights. No real record appears here."""
import duckdb
import pytest

from disruption_replay.chains import build_chains
from disruption_replay.ingest import BTS_COLUMNS, build_flights


def row(tail, origin, dest, dep, elapsed, dep_delay=0, arr_delay=0, cancelled=0, diverted=0, date="2026-07-01"):
    r = dict.fromkeys(BTS_COLUMNS, "")
    r.update(FlightDate=date, Reporting_Airline="ZZ", Tail_Number=tail, Flight_Number_Reporting_Airline="1",
             Origin=origin, Dest=dest, CRSDepTime=dep, CRSArrTime="0000", CRSElapsedTime=str(elapsed),
             DepDelay=str(dep_delay), ArrDelay=str(arr_delay), Cancelled=f"{cancelled}.00", Diverted=f"{diverted}.00")
    return r


@pytest.fixture
def load():
    def run(rows):
        con = duckdb.connect()
        con.execute("set timezone='UTC'")
        con.execute("create table airports(iata text, tz text)")
        con.execute("insert into airports values ('EST','America/New_York'),('CST','America/Chicago'),('PST','America/Los_Angeles')")
        con.execute(f"create table raw_flights ({', '.join(c + ' text' for c in BTS_COLUMNS)})")
        for r in rows:
            con.execute(f"insert into raw_flights values ({','.join('?' * len(BTS_COLUMNS))})", [r[c] for c in BTS_COLUMNS])
        build_flights(con)
        build_chains(con)
        return con
    return run


def status(con):
    return dict(con.execute("select tail, status from chains").fetchall())


def test_clean_chain_across_a_time_zone_change(load):
    con = load([row("N1", "EST", "CST", "0800", 120), row("N1", "CST", "EST", "0945", 110)])
    assert status(con) == {"N1": "clean"}
    # 08:00 Eastern is 12:00 UTC. The flight lands at 14:00 UTC, which is 09:00 Central.
    assert str(con.execute("select crs_arr_utc from flights where origin='EST'").fetchone()[0]) == "2026-07-01 14:00:00"


def test_airport_break(load):
    assert status(load([row("N1", "EST", "CST", "0800", 120), row("N1", "PST", "EST", "1200", 300)])) == {"N1": "airport break"}


def test_time_break(load):
    assert status(load([row("N1", "EST", "CST", "0800", 120, arr_delay=90), row("N1", "CST", "EST", "0945", 110)])) == {"N1": "time break"}


def test_overnight_flight_lands_the_next_day(load):
    con = load([row("N1", "PST", "EST", "2300", 300, dep_delay=30, arr_delay=20)])
    assert str(con.execute("select arr_utc from flights").fetchone()[0]) == "2026-07-02 11:20:00"
    assert status(con) == {"N1": "clean"}


def test_diversion_is_not_counted_as_a_break(load):
    con = load([row("N1", "EST", "CST", "0800", 120, arr_delay="", diverted=1), row("N1", "PST", "EST", "1200", 300)])
    assert status(con) == {"N1": "diverted"}


def test_missing_tail_and_cancelled_flights_stay_out_of_chains(load):
    con = load([row("", "EST", "CST", "0800", 120), row("N2", "EST", "CST", "0800", 120, "", "", cancelled=1)])
    assert status(con) == {}
    assert con.execute("select count(*) from flights where tail is null").fetchone()[0] == 1


def test_midnight_written_as_2400(load):
    con = load([row("N1", "EST", "CST", "2400", 120)])
    assert str(con.execute("select crs_dep_utc from flights").fetchone()[0]) == "2026-07-02 04:00:00"
