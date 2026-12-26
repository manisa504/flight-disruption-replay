"""Planner tests on invented flights."""
import json
from datetime import datetime

import pytest
from test_simulator import GROUPS, PARAMS, TURNS, flight, flights

from disruption_replay import planners
from disruption_replay.compare import HELD_OUT, refuse_held_out
from disruption_replay.days import split
from disruption_replay.planners import METHODS, candidates, optimizer, perfect_foresight, replay, simple_rule
from disruption_replay.simulator import Swap, make_day, total_delay
from disruption_replay.view import project_line, view_at
from disruption_replay.weather import storm_periods


@pytest.fixture
def day():
    # At 720, flight 1 is 120 minutes overdue, so its aircraft will miss the 830 departure.
    rows = [f for f in flights() if f.tail != "N1"] + [
        flight(1, "N1", "BOS", "ATL", 600, delay=180), flight(2, "N1", "ATL", "MCO", 830, delay=100), flight(3, "N1", "MCO", "ATL", 990, delay=85)]
    return make_day(rows, GROUPS, TURNS)


def test_no_action_keeps_the_recorded_day(day):
    out = replay(day, METHODS["no_action"], PARAMS)
    assert out["log"] == [] and out["chains"] == day.chains


@pytest.mark.parametrize("name", ["simple_rule", "optimizer"])
def test_planner_finds_the_helpful_swap(day, name):
    before = replay(day, METHODS["no_action"], PARAMS)
    after = replay(day, METHODS[name], PARAMS)
    assert [x["swap"] for x in after["log"] if x["applied"]] == [Swap(720, 2, 5)]
    assert total_delay(day, after["times"]) < total_delay(day, before["times"])


def test_candidates_obey_the_shared_limits(day):
    view = view_at(day, 780)
    assert candidates(view, PARAMS, {})
    for c in candidates(view, PARAMS, {}):
        assert c["saving"] >= planners.MIN_SAVING and c["a"]["row"]["origin"] == c["b"]["row"]["origin"]
    assert candidates(view, PARAMS, {"N1": planners.MAX_PER_AIRCRAFT}) == []
    assert candidates(view_at(day, 871), PARAMS, {}) == [], "flight 5 leaves at 900, with less than 30 minutes of notice"


def test_replay_enforces_limits_even_when_a_planner_ignores_them(day):
    greedy = lambda view, params, used: [Swap(view["now"], 2, 7)] * 9
    out = replay(day, greedy, PARAMS)
    assert not any(x["applied"] for x in out["log"])
    assert len(out["log"]) == planners.MAX_PER_HOUR * len(planners.DECISION_HOURS)


def test_optimizer_uses_each_aircraft_once():
    a = lambda t: {"tail": t}
    options = [{"swap": 1, "saving": 50, "a": a("X"), "b": a("Y")}, {"swap": 2, "saving": 40, "a": a("X"), "b": a("Z")},
               {"swap": 3, "saving": 40, "a": a("W"), "b": a("Y")}]
    assert planners.choose(options) == [2, 3]


def test_fr_05_replay_is_repeatable(day):
    a, b = replay(day, optimizer, PARAMS), replay(day, optimizer, PARAMS)
    assert (a["log"], a["times"]) == (b["log"], b["times"])


def test_perfect_foresight_is_never_worse_than_no_action(day):
    base = total_delay(day, replay(day, METHODS["no_action"], PARAMS)["times"])
    assert total_delay(day, replay(day, perfect_foresight(day), PARAMS)["times"]) <= base


def test_fr_08_a_visible_storm_forecast_changes_the_projection(day):
    params = {**PARAMS, "storm_extra": {**PARAMS["extra"], "hub_on_time": 25}}
    rows = [{"id": 1, "origin": "ATL", "sched_dep": 900, "sched_arr": 1000, "status": "scheduled"}]
    clear = project_line(rows, 45, {"now": 800, "forecast": {"ATL": []}}, params)
    storm = project_line(rows, 45, {"now": 800, "forecast": {"ATL": [(890, 960)]}}, params)
    assert storm[1][0] - clear[1][0] == 25


def test_storm_periods_end_at_the_next_forecast_line():
    t = lambda h: datetime(2026, 7, 1, h)
    lines = [(t(1), t(2), None, False, "[]", 6, None), (t(1), t(10), None, False, "['TSRA']", 3, None),
             (t(1), t(14), None, False, "[]", 6, None), (t(1), t(16), t(18), False, "['-TSRA']", 4, None)]
    assert storm_periods(lines) == [(t(10), t(14)), (t(16), t(18))]


def test_held_out_days_are_frozen_and_refused():
    import csv
    held = json.loads(HELD_OUT.read_text())["days"]
    with open(HELD_OUT.parent / "days.csv") as f:
        storm = sorted({r["day"] for r in csv.DictReader(f) if r["is_storm"] == "true"})
    assert held == sorted(split(storm)[1]) and len(held) == 20
    with pytest.raises(SystemExit):
        refuse_held_out([held[0]])


def test_same_night_airport_option_blocks_other_swaps(day):
    # N1 ends at ATL and N2 ends at TPA.
    assert candidates(view_at(day, 720), PARAMS, {})
    assert candidates(view_at(day, 720), {**PARAMS, "same_night_airport": True}, {}) == []


def test_fr_05_ties_are_broken_in_a_fixed_way():
    a = lambda t: {"tail": t}
    options = [{"swap": n, "saving": 40, "a": a("X"), "b": a(f"Y{n}")} for n in range(20)]
    assert planners.choose(options) == [0]


def test_a_swap_keeps_the_number_of_aircraft_at_each_night_airport(day):
    after = replay(day, optimizer, PARAMS)["chains"]
    night = lambda chains: sorted((day.groups[t], day.flights[ids[-1]].dest) for t, ids in chains.items())
    assert after != day.chains and night(after) == night(day.chains)
