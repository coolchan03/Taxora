"""Shared input helpers for state return modules. Not a state module and has no public entry point."""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal(0)


def whole(v):
    """Round to whole dollars: under 50 cents drops, 50 cents and over rounds up."""
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def signed(v):
    return whole(money(v))


def nonneg(prefix, label, v):
    m = whole(money(v))
    if m < 0:
        raise ValueError(f"{prefix} {label} cannot be negative.")
    return m


def count(prefix, label, v, maximum=99):
    if type(v) is not int or not 0 <= v <= maximum:
        raise ValueError(f"{prefix} {label} must be a whole number from 0 to {maximum}.")
    return v


def status(prefix, value, allowed):
    if value not in allowed:
        raise ValueError(f"{prefix} filing status must be one of " + ", ".join(allowed) + ".")


def gate_inputs(prefix, reviewed, part_year_or_nonresident):
    if not reviewed:
        raise ValueError(f"{prefix} input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError(f"{prefix} part-year and nonresident returns are not supported.")
