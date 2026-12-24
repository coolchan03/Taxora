"""Georgia 2025 Form 600S Schedules 5-8, hand-checked."""
from decimal import Decimal

import pytest

from taxora import release_scope
from taxora import state_ga_form600s_income as ga

on = pytest.mark.skipif(not release_scope.states_active(), reason="TAXORA_STATES is off")


@pytest.mark.v1_states_off
def test_refuses_when_switch_off(monkeypatch):
    monkeypatch.delenv("TAXORA_STATES", raising=False)
    with pytest.raises(ValueError, match="GA state workpaper is not active"):
        ga.compute_600s_net_income(schedule6="bad")


@on
def test_hand_checked_return():
    out = ga.compute_600s_net_income(
        schedule6={"1": 500000, "2": "-20000", "3a": 30000, "3b": 10000, "4a": 1000, "4e": 4000, "6": 500},
        schedule7={"1": 2000, "2": 3000}, schedule8={"1": 1500}, allocated_everywhere=6000,
        ga_ratio="0.333333", allocated_to_georgia=2500, reviewed=True)
    # 500000 - 20000 + 20000 + 1000 + 4000 + 500 = 505500; + 5000 - 1500 = 509000
    assert (out["s6"]["3c"], out["s6"]["7"], out["s6"]["11"]) == (20000, 505500, 509000)
    # (509000 - 6000) x 0.333333 = 167666.499 -> 167666; + 2500
    assert (out["s5"]["3"], out["s5"]["5"], out["s5"]["7"]) == (503000, 167666, 170166)


@on
def test_loss_rounds_half_away_from_zero():
    out = ga.compute_600s_net_income(schedule6={"1": -5}, ga_ratio=Decimal("0.5"), reviewed=True)
    assert out["s5"]["5"] == -3


@on
def test_refusals():
    base = dict(schedule6={"1": 100}, ga_ratio="1", reviewed=True)
    for change, text in (
        ({"reviewed": False}, "reviewed"), ({"schedule6": {"1": "1.50"}}, "whole-dollar"),
        ({"schedule6": {"3c": 5}}, "no enterable line"), ({"schedule7": {"4": 1}}, "no enterable line"),
        ({"ga_ratio": None}, "ratio"), ({"ga_ratio": "1.5"}, "exceed"),
        ({"ga_ratio": "0.1234567"}, "six decimals"), ({"ga_ratio": "-0.5"}, "ratio"),
    ):
        with pytest.raises(ValueError, match=text):
            ga.compute_600s_net_income(**{**base, **change})
