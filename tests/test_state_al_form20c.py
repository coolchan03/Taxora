"""Alabama 2025 Form 20C lines 1-19, hand-checked."""
from decimal import Decimal

import pytest

from taxora import release_scope
from taxora import state_al_form20c as al

on = pytest.mark.skipif(not release_scope.states_active(), reason="TAXORA_STATES is off")


@pytest.mark.v1_states_off
def test_refuses_when_switch_off(monkeypatch):
    monkeypatch.delenv("TAXORA_STATES", raising=False)
    with pytest.raises(ValueError, match="AL state workpaper is not active"):
        al.compute_20c(line1_federal_taxable_income="bad", apportionment_percent=None)


@on
def test_hand_checked_return():
    out = al.compute_20c(
        line1_federal_taxable_income="1000000", line2_federal_nol="50000",
        schedule_a={"1": "20000", "6a": "9000", "6b": "4000", "13": "15000"},
        line5_nonbusiness_everywhere="-10000", apportionment_percent="25", line9_nonbusiness_alabama="4000",
        line11a_federal_tax="30000", line11b_health_premiums="1000", line13_nol="40000",
        line18_credits="500", reviewed=True)
    # Sch A: 25,000 - 15,000 = 10,000. Line 4 = 1,060,000; 6 = 1,050,000; 8 = 262,500; 10 = 266,500
    assert (out["3"], out["4"], out["6"], out["8"], out["10"]) == (10000, 1060000, 1050000, 262500, 266500)
    # 12 = 235,500; 14 = 195,500; 15 = 12,707.50; 19 = 12,207.50
    assert (out["12"], out["14"], out["15"], out["19"]) == (235500, 195500, Decimal("12707.50"), Decimal("12207.50"))


@on
def test_loss_has_no_tax():
    out = al.compute_20c(line1_federal_taxable_income="-5000", apportionment_percent="100", reviewed=True)
    assert out["14"] == -5000 and out["19"] == 0


@on
def test_refusals():
    base = dict(line1_federal_taxable_income="1000", apportionment_percent="100", reviewed=True)
    for change, text in (
        ({"reviewed": False}, "reviewed"), ({"line13_nol": "1001"}, "line 13"),
        ({"line16_lifo_deferral": "66"}, "line 16"), ({"line18_credits": "66"}, "line 18"),
        ({"schedule_a": {"6b": "1"}}, "6b"), ({"schedule_a": {"26": "1"}}, "no enterable line"),
        ({"apportionment_percent": "101"}, "line 7"), ({"apportionment_percent": "x"}, "line 7"),
        ({"line2_federal_nol": "-1"}, "line 2"),
    ):
        with pytest.raises(ValueError, match=text):
            al.compute_20c(**{**base, **change})
