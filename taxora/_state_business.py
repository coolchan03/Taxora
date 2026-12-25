"""Shared input and settlement helpers for the state business returns (no state rule lives here; not a state module, no public entry point)."""
from decimal import Decimal, ROUND_HALF_UP

from taxora.whole_dollars import ZERO, amount, signed, whole
from .diagnostics import refuse


def total(lines, names):
    return sum((lines.get(k, ZERO) for k in names), ZERO)


def over(a, b):
    """a less b, not below zero."""
    return max(a - b, ZERO)


def read(state, entered, boxes, negative=()):
    """{line: whole dollars} for every box; blank is zero, an unknown box is refused, and only the lines in `negative` (or every line, for True) may be below zero."""
    names, entered = [k for k, *_ in boxes], entered or {}
    unknown = sorted(set(entered) - set(names))
    if unknown:
        raise refuse(' State Business', 'n/a', f"{state}: no such line: {', '.join(unknown)}.", f"{state}: no such line: {', '.join(unknown)}.")
    free = names if negative is True else negative
    return {k: signed(str(entered.get(k) or "0")) if k in free else amount(state, f"line {k}", str(entered.get(k) or "0")) for k in names}


def reviewed_only(state, form, reviewed):
    if reviewed is not True:
        raise refuse(' State Business', 'n/a', f"{state} {form} input must be reviewed.", f"{state} {form} input must be reviewed.")


def one_of(state, label, value, choices):
    if value not in choices:
        raise refuse(' State Business', 'n/a', f"{state} {label} must be one of " + ", ".join(choices) + ".", f"{state} {label} must be one of " + ", ".join(choices) + ".")
    return value


def rounded(value, places):
    return value.quantize(Decimal(10) ** -places, ROUND_HALF_UP)


def share(state, label, part, everywhere, places, *, limit=True):
    """part / everywhere as a fraction with `places` decimals (rounded half up); zero over zero is refused."""
    if everywhere <= 0:
        raise refuse(' State Business', 'n/a', f"{state} {label}: the everywhere amount must be above zero.", f"{state} {label}: the everywhere amount must be above zero.")
    if limit and part > everywhere:
        raise refuse(' State Business', 'n/a', f"{state} {label}: the in-state amount cannot be more than the everywhere amount.", f"{state} {label}: the in-state amount cannot be more than the everywhere amount.")
    return rounded(part / everywhere, places)


def times(value, rate):
    return whole(value * Decimal(rate))


def split_percent(fraction, places):
    """A fraction as (whole percent, 'code:' decimals) for a percent printed over two boxes."""
    left, right = f"{fraction * 100:.{places}f}".split(".")
    return Decimal(left), "code:" + right


def split_ratio(ratio, places):
    """A ratio as (whole number, 'code:' decimals) for a factor printed over two boxes."""
    left, right = f"{ratio:.{places}f}".split(".")
    return "code:" + left, "code:" + right


def exclusive(state, label, typed, rows):
    """Refuse an amount typed on a line that a filled-in schedule computes."""
    if rows and Decimal(str(typed or "0")):
        raise refuse(' State Business', 'n/a', f"{state} {label}: enter the schedule or the amount, not both.", f"{state} {label}: enter the schedule or the amount, not both.")
