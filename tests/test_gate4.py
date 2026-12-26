import pytest

from disruption_replay.gate4 import open_once, worst_days


def test_held_out_days_are_scored_once(tmp_path):
    open_once(tmp_path / "none.json")
    (tmp_path / "done.json").write_text("{}")
    with pytest.raises(SystemExit):
        open_once(tmp_path / "done.json")


def test_worst_days_have_the_smallest_saving():
    rows = [{"day": d, "method": m, "delay_minutes": v} for d, a, b in (("x", 100, 99), ("y", 100, 90), ("z", 100, 102))
            for m, v in (("no_action", a), ("optimizer", b))]
    assert worst_days(rows, count=2) == [{"day": "z", "saved_pct": -2.0}, {"day": "x", "saved_pct": 1.0}]
