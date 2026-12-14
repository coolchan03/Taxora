from decimal import Decimal

import pytest

from taxora.money import ROUND_HALF_EVEN, Money, MoneyError


def test_rejects_floats_and_bools():
    with pytest.raises(MoneyError):
        Money(0.1)
    with pytest.raises(MoneyError):
        Money(True)
    with pytest.raises(MoneyError):
        Money("12") * 1.5


def test_exact_addition():
    assert Money("0.1") + Money("0.2") == Money("0.3")


def test_parses_accounting_formats():
    assert Money("(1,234.50)") == Money("-1234.50")
    assert Money("$2,000") == Money(2000)
    with pytest.raises(MoneyError):
        Money("abc")
    with pytest.raises(MoneyError):
        Money("NaN")


def test_currency_mismatch():
    with pytest.raises(MoneyError):
        Money(1, "USD") + Money(1, "CAD")
    with pytest.raises(MoneyError):
        Money(1, "usd")


def test_explicit_rounding():
    assert Money("2.5").round_dollars() == Money(3)
    assert Money("2.5").round_dollars(ROUND_HALF_EVEN) == Money(2)
    assert Money("-2.5").round_dollars() == Money(-3)
    assert Money("1.005").round_cents() == Money("1.01")


def test_division_and_ratio():
    assert (Money(100) / 3).round_cents() == Money("33.33")
    assert Money(50).ratio(Money(200)) == Decimal("0.25")
    with pytest.raises(MoneyError):
        Money(1) / 0
    with pytest.raises(MoneyError):
        Money(1) * Money(2)


def test_sum_min_max_clamp():
    assert Money.sum([Money(1), Money("2.25")]) == Money("3.25")
    assert Money(-5).clamp_floor_zero() == Money(0)
    assert Money(3).min(2) == Money(2)
    assert Money(3).max(4) == Money(4)


def test_negative_zero_normalised_and_hash():
    assert Money("-0.00") == Money(0)
    assert len({Money("1.0"), Money("1.00")}) == 1


def test_json_roundtrip_and_str():
    m = Money("-1234.5")
    assert Money.from_json(m.to_json()) == m
    assert str(m) == "-1,234.50"
    assert str(Money("1.005")) == "1.005"
