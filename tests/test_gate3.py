from disruption_replay.gate3 import overlap, paired
from disruption_replay.simulator import Swap


def test_overlap_ignores_the_order_of_a_pair():
    a, b, c = Swap(0, 1, 2), Swap(0, 2, 1), Swap(0, 3, 4)
    got = overlap([a], [b, c], {a: 50, b: 50, c: 40})
    assert (got["shared"], got["same"], got["agent_predicted"], got["optimizer_predicted"]) == (1, False, 50, 90)


def test_paired_difference_is_positive_when_the_agent_saves_more():
    rows = [{"day": d, "method": m, "delay_minutes": v} for d in ("x", "y")
            for m, v in (("no_action", 100), ("optimizer", 95), ("agent", 90))]
    got = paired(rows, "optimizer")
    assert (got["minutes"], got["mean_daily_pct"], got["days_agent_better"]) == (10, 5, 2)
