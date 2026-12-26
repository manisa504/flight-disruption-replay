import pytest

from disruption_replay.spend import Ledger, SpendingLimit


def test_calls_stop_at_the_monthly_limit(tmp_path):
    ledger = Ledger(tmp_path / "spend.json", limit=1.0, month="2026-12")
    ledger.check("gemini-3.8-flash")
    assert ledger.add("gemini-3.8-flash", 400_000, 60_000) == pytest.approx(1.05)
    with pytest.raises(SpendingLimit):
        Ledger(tmp_path / "spend.json", limit=1.0, month="2026-12").check("gemini-3.8-flash")
    Ledger(tmp_path / "spend.json", limit=1.0, month="2027-01").check("gemini-3.8-flash")


def test_a_model_without_a_price_is_refused(tmp_path):
    with pytest.raises(SpendingLimit):
        Ledger(tmp_path / "spend.json", limit=1.0).check("gemini-unknown")
