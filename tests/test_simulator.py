"""Simulator, swap and leakage tests on invented flights."""
from dataclasses import replace

import pytest

from disruption_replay.simulator import Flight, InvalidSwap, Swap, apply_swap, make_day, run_plan, simulate, total_delay
from disruption_replay.view import project, view_at

TURNS = {"Boeing 737-800": 45, "Boeing 717-200": 40, "Boeing 767-300": 65, "default": 60}
PARAMS = {"block_change": 0, "extra": {"hub_late": 0, "hub_on_time": 0, "other_late": 0, "other_on_time": 0}}


def flight(i, tail, origin, dest, dep, block=100, delay=0, arr_change=0, cancelled=False):
    if cancelled:
        return Flight(i, tail, str(i), origin, dest, dep, dep + block, True)
    return Flight(i, tail, str(i), origin, dest, dep, dep + block, False, dep + delay, dep + block + delay + arr_change)


def flights():
    return [
        flight(1, "N1", "BOS", "ATL", 600, delay=180),       # arrives 880, ready 925
        flight(2, "N1", "ATL", "MCO", 760, delay=170),       # 5 minutes of its own delay
        flight(3, "N1", "MCO", "ATL", 920, delay=155),
        flight(4, "N2", "RDU", "ATL", 600),                  # arrives 700, ready 745
        flight(5, "N2", "ATL", "TPA", 900, delay=30),
        flight(6, "N3", "JAX", "ATL", 600),
        flight(7, "N3", "ATL", "SAV", 790),
        flight(8, "N4", "LAX", "ATL", 400),
        flight(9, "N4", "ATL", "SFO", 780),
    ]


GROUPS = {"N1": "Boeing 737-800", "N2": "Boeing 737-800", "N3": "Boeing 717-200", "N4": "Boeing 737-800"}


@pytest.fixture
def day():
    return make_day(flights(), GROUPS, TURNS)


def test_recorded_day_is_reproduced_exactly(day):
    for i, (dep, arr) in simulate(day).items():
        assert (dep, arr) == (day.flights[i].rec_dep, day.flights[i].rec_arr)


def test_fr_02_delay_passes_to_the_next_flight_after_the_turnaround(day):
    assert day.flights[2].base == 925 and day.flights[2].extra == 5
    late = [replace(f, extra=f.extra + 60) if f.id == 1 else f for f in day.flights.values()]
    day.flights = {f.id: f for f in late}
    assert simulate(day)[2][0] == 925 + 60 + 5


def test_swap_moves_the_late_aircraft_and_keeps_each_flights_own_delay(day):
    before = total_delay(day, simulate(day))
    times, chains, rejected = run_plan(day, [Swap(750, 2, 5)])
    assert not rejected and chains["N2"] == (4, 2, 3) and chains["N1"] == (1, 5)
    assert times[2][0] == 780 + 5      # 30 minutes after the decision, plus its own 5 minutes
    assert times[5][0] == 925 + 30     # the late aircraft is ready at 925
    assert total_delay(day, times) < before


@pytest.mark.parametrize("swap,reason", [
    (Swap(750, 2, 7), "different aircraft type"),
    (Swap(750, 3, 5), "different airport"),
    (Swap(940, 2, 5), "flight already departed"),
    (Swap(750, 2, 3), "both flights use the same aircraft"),
    (Swap(750, 2, 9), "aircraft may be on an unseen flight"),
    (Swap(750, 2, 99), "unknown flight")])
def test_fr_03_illegal_swaps_are_rejected(day, swap, reason):
    with pytest.raises(InvalidSwap, match=reason):
        apply_swap(day, day.chains, swap)


def test_wide_body_swaps_are_rejected():
    day = make_day(flights(), {**GROUPS, "N1": "Boeing 767-300", "N2": "Boeing 767-300"}, TURNS)
    with pytest.raises(InvalidSwap, match="wide body"):
        apply_swap(day, day.chains, Swap(750, 2, 5))


def test_earlier_departure_still_meets_the_hold_at_the_airport():
    # Five other flights lose 50 minutes at ATL between 720 and 780.
    held = [flight(20 + n, f"H{n}", "ATL", "CLT", 730 + n, delay=50) for n in range(5)]
    day = make_day(flights() + held, {**GROUPS, **{f"H{n}": "Boeing 717-200" for n in range(5)}}, TURNS)
    times, _, _ = run_plan(day, [Swap(725, 2, 5)])
    assert times[2][0] == 760 + 50     # the decision at 725 allows a departure from 755


def test_unusable_aircraft_are_locked():
    broken = flights() + [flight(10, "N5", "ATL", "BOS", 600), flight(11, "N5", "DEN", "ATL", 900)]
    day = make_day(broken, {**GROUPS, "N5": "Boeing 737-800"}, TURNS)
    assert day.locked == {"N5"} and 10 not in simulate(day)


def test_fr_05_same_plan_gives_the_same_result(day):
    plan = [Swap(750, 2, 5), Swap(750, 7, 2)]
    assert run_plan(day, plan) == run_plan(day, list(reversed(plan)))


def test_fr_11_a_cancelled_flight_never_flies():
    day = make_day(flights() + [flight(12, "N2", "TPA", "ATL", 1100, cancelled=True)], GROUPS, TURNS)
    times, chains, _ = run_plan(day, [Swap(750, 2, 5)])
    assert 12 in chains["N1"] and 12 not in times


def test_ac_02_changing_the_future_does_not_change_the_view(day):
    now = 750
    changed = [f if f.rec_dep <= now else replace(f, rec_dep=f.rec_dep + 90, rec_arr=f.rec_arr + 90) for f in flights()]
    # Flight 1 is in the air at 750 in this case, so only its landing changes.
    changed = [replace(f, rec_arr=f.rec_arr + 40) if f.id == 1 else f for f in changed]
    other = make_day(changed, GROUPS, TURNS)
    assert simulate(other) != simulate(day)
    assert view_at(other, now) == view_at(day, now)
    assert project(view_at(other, now), PARAMS) == project(view_at(day, now), PARAMS)


def test_ac_02_a_cancellation_is_hidden_until_scheduled_departure():
    day = make_day(flights() + [flight(12, "N2", "TPA", "ATL", 1100, cancelled=True)], GROUPS, TURNS)
    status = lambda now: view_at(day, now)["aircraft"]["N2"]["flights"][-1]["status"]
    assert status(1099) == "scheduled" and status(1100) == "cancelled"


def test_projection_passes_a_known_delay_forward(day):
    view = view_at(day, 790)   # Flight 1 left 180 minutes late and is still in the air.
    assert project(view, PARAMS)[2][0] == 925


def test_a_swapped_flight_never_leaves_before_the_decision(day):
    # Flight 2 was due at 760 and is overdue at 860. A ready aircraft cannot take it back in time.
    times, _, rejected = run_plan(day, [Swap(860, 2, 5)])
    assert not rejected and times[2][0] >= 860 + 30 and times[5][0] >= 860 + 30
