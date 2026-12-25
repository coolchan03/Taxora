"""Shared whole-dollar helpers for state return modules (no state rules live here).

Rounding: under 50 cents drops, 50 cents and over rounds up (the rule printed on the state returns that use whole dollars).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal(0)


def whole(value) -> Decimal:
    return value.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def signed(value) -> Decimal:
    """A whole-dollar amount that may be negative (for example federal AGI)."""
    return whole(money(value))


def amount(state: str, label: str, value) -> Decimal:
    """A non-negative whole-dollar amount."""
    out = whole(money(value))
    if out < 0:
        raise refuse('Whole Dollars', 'n/a', f"{state} {label} cannot be negative.", f"{state} {label} cannot be negative.")
    return out


def count(state: str, label: str, value, maximum: int = 99) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise refuse('Whole Dollars', 'n/a', f"{state} {label} must be a whole number from 0 to {maximum}.", f"{state} {label} must be a whole number from 0 to {maximum}.")
    return value


def check_common(state: str, *, reviewed, part_year_or_nonresident, filing_status, statuses):
    """Refuse unreviewed input, part-year or nonresident returns, and an unknown filing status."""
    if not reviewed:
        raise refuse('Whole Dollars', 'n/a', f"{state} input must be reviewed.", f"{state} input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('Whole Dollars', 'n/a', f"{state} part-year and nonresident returns are not supported.", f"{state} part-year and nonresident returns are not supported.")
    if filing_status not in statuses:
        raise refuse('Whole Dollars', 'n/a', f"{state} filing status must be one of " + ", ".join(statuses) + ".", f"{state} filing status must be one of " + ", ".join(statuses) + ".")
