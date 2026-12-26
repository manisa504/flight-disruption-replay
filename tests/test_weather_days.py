"""Forecast visibility, day rules and type groups on invented data."""
from datetime import datetime

import duckdb
import pytest

from disruption_replay.days import build_hub_days, shuffled, split
from disruption_replay.types import model_group
from disruption_replay.weather import visible_forecast


@pytest.fixture
def con():
    c = duckdb.connect()
    c.execute("set timezone='UTC'")
    return c


def test_fr_01_later_and_amended_forecasts_stay_hidden(con):
    con.execute("""create table taf(hub text, issued_utc timestamp, from_utc timestamp, end_utc timestamp, is_tempo bool,
      wx text, visibility double, gust double)""")
    for issued, wx in [("2026-07-01 11:30", "first"), ("2026-07-01 13:10", "amended"), ("2026-07-01 17:30", "next")]:
        con.execute("insert into taf values ('AAA', ?, '2026-07-01 18:00', null, false, ?, 6, null)", [issued, wx])
    seen = lambda h, m: [r[4] for r in visible_forecast(con, "AAA", datetime(2026, 7, 1, h, m))]
    assert seen(11, 0) == []
    assert seen(13, 9) == ["first"]
    assert seen(13, 10) == ["amended"]
    assert seen(17, 0) == ["amended"]


def build(con, storm_hours, departures, gust="null"):
    con.execute("create or replace table airports(iata text, tz text)")
    con.execute("insert into airports values ('AAA', 'America/New_York')")
    con.execute("create or replace table metar(hub text, observed_utc timestamp, wx text, visibility double, gust double)")
    con.execute("create or replace table flights(carrier text, origin text, origin_tz text, crs_dep_utc timestamp)")
    for h in range(6, 22):
        wx = "+TSRA" if h in storm_hours else ""
        con.execute(f"insert into metar values ('AAA', timestamp '2026-07-01 00:52' + interval {h + 4} hour, ?, 10, {gust})", [wx])
        for _ in range(departures.get(h, 1)):
            con.execute(f"insert into flights values ('ZZ','AAA','America/New_York', timestamp '2026-07-01 00:05' + interval {h + 4} hour)")
    build_hub_days(con, "ZZ", ("AAA",))
    return con.execute("select storm, normal from day_types").fetchone()


def test_storm_day_needs_two_hours_and_enough_departures(con):
    assert build(con, {15, 16}, {}) == (True, False)
    assert build(con, {15}, {15: 20}) == (False, False)
    assert build(con, {15, 16}, {8: 100}) == (False, False)


def test_normal_day_needs_calm_weather(con):
    assert build(con, set(), {}) == (False, True)
    assert build(con, set(), {}, gust="30") == (False, False)


def test_split_is_repeatable_and_does_not_overlap():
    days = [f"2026-07-{d:02}" for d in range(1, 32)]
    development, held_out = split(days)
    assert (development, held_out) == split(list(reversed(days)))
    assert len(development) == 10 and len(held_out) == 20 and not set(development) & set(held_out)
    assert shuffled(days) != days


@pytest.mark.parametrize("model,group", [
    ("737-832", "Boeing 737-800"), ("737-8", "Boeing 737 MAX 8"), ("737-932ER", "Boeing 737-900ER"),
    ("737-9GPER", "Boeing 737-900ER"), ("737-924", "Boeing 737-900"), ("A321-211", "Airbus A321ceo"),
    ("A321-271NX", "Airbus A321neo"), ("BD-500-1A11", "Airbus A220-300"), ("757-232", "Boeing 757-200"),
    ("UNKNOWN-1", "UNKNOWN-1"), (None, None)])
def test_fr_03_model_groups(model, group):
    assert model_group(model) == group
