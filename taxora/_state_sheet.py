"""Shared helper for state schedules entered one box at a time. Not a state module and has no public entry point.

A schedule function takes keyword parameters named "line_<number>[<letter>]_<words>"; `entered` turns them into a
{line: whole-dollar Decimal} dict. Blank boxes are zero. A negative amount is refused unless the line is in `signed`.
"""
import re
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money

_NAME = re.compile(r"line_(\d+[a-z]*\d?|[a-z]\d*)(?:_|$)")


def entered(prefix, values, signed=(), cents=False):
    """`values` is the calling function's locals(). Names that are not line boxes are ignored, `reviewed` must be true."""
    if not values.get("reviewed"):
        raise ValueError(f"{prefix} input must be reviewed.")
    lines = {}
    for name, value in values.items():
        match = _NAME.match(name)
        if not match:
            continue
        line = match.group(1)
        amount = money(value if value not in (None, "") else "0")
        amount = amount if cents else whole(amount)
        if amount < 0 and line not in signed:
            raise ValueError(f"{prefix} line {line} cannot be negative.")
        lines[line] = amount
    return lines


def total(lines, *names):
    return sum((lines[n] for n in names), ZERO)


def ratio(top, bottom, places, cap=True):
    """top / bottom rounded to `places` decimals, held between 0 and 1 when `cap`."""
    if bottom <= 0:
        return ZERO
    value = (Decimal(top) / Decimal(bottom)).quantize(Decimal(1).scaleb(-places), rounding="ROUND_HALF_UP")
    return min(Decimal(1), max(ZERO, value)) if cap else value


def brackets(amount, table):
    """`table` is ((over, base tax, rate), ...) in rising order; returns the unrounded tax."""
    for over, base, rate in reversed(table):
        if amount > over:
            return Decimal(base) + (amount - Decimal(over)) * Decimal(rate)
    return ZERO


def settle(prefix, lines, tax, paid, *, due, refund):
    """Write the balance due or the overpayment line."""
    lines[due] = max(ZERO, lines[tax] - lines[paid])
    lines[refund] = max(ZERO, lines[paid] - lines[tax])
