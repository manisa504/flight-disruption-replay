"""Winter study tests on invented data."""
from disruption_replay.winter import carried, day_type, months, test_types as check_types, weather_days, winter_of


def test_day_types_put_snow_before_rain():
    w = lambda snow, rain: {"snow_hours": snow, "rain_inches": rain}
    assert [day_type(w(9, 1.6)), day_type(w(2, 1.5)), day_type(w(2, 0.9))] == ["snow", "heavy rain", "ordinary"]


def test_weather_day_counts_each_hour_once(tmp_path):
    p = tmp_path / "w.csv"
    p.write_text("station,valid,wxcodes,vsby,p01i\nX,2026-01-01 06:10,-SN,0.5,0.05\nX,2026-01-01 06:53,SN,0.75,0.10\n"
                 "X,2026-01-01 02:53,SN,5,0.20\nX,2026-01-01 09:53,,10,\n")
    assert weather_days(p)["2026-01-01"] == {"rain_inches": 0.3, "snow_hours": 1, "low_visibility_hours": 1, "hours": 3}


def test_carried_delay_stops_when_the_aircraft_catches_up():
    legs = [("SEA", 600, 90, 790), ("DEN", 760, 70, 930), ("ORD", 1100, 20, 1220), ("BOS", 1200, 60, 1400)]
    # Ready at 830 for a 760 departure carries 70 minutes. Ready at 970 for 1100 carries none.
    assert carried(legs, "SEA") == (70, {"DEN"})
    assert carried([("SEA", 600, 5, 700), ("DEN", 700, 40, 900)], "SEA") == (0, set())


def test_winters_and_months():
    assert months([2021]) == [(2021, 11), (2021, 12), (2022, 1), (2022, 2)]
    assert winter_of("2022-02-01") == winter_of("2021-11-30") == 2021


def test_accuracy_test_never_uses_the_same_winter():
    rows = [{"airport": "SEA", "day": f"{y}-12-0{d}", "type": "snow", "late_pct": 50 if y != 2025 else 90, "cancelled_pct": 0,
             "delay_per_flight": 0, "carried_minutes": 0, "other_airports": 0} for y in (2023, 2024, 2025) for d in (1, 2, 3)]
    late = check_types(rows)["SEA snow"]["late_pct"]
    assert late["tested"] == 9 and late["error"] > 10
