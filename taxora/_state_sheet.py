"""Shared helper for state schedules entered one box at a time. Not a state module and has no public entry point.

A schedule function takes keyword parameters named "line_<number>[<letter>]_<words>"; `entered` turns them into a
{line: whole-dollar Decimal} dict. Blank boxes are zero. A negative amount is refused unless the line is in `signed`.
"""
import functools
import inspect
import re
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_NAME = re.compile(r"line_(\d+[a-z]*\d?|[a-z]\d+[a-z]?|[a-z])(?:_|$)")


def entered(prefix, values, signed=(), cents=False):
    """`values` is the calling function's locals(). Names that are not line boxes are ignored, `reviewed` must be true."""
    if not values.get("reviewed"):
        raise refuse(' State Sheet', 'n/a', f"{prefix} input must be reviewed.", f"{prefix} input must be reviewed.")
    lines = {}
    for name, value in values.items():
        match = _NAME.match(name)
        if not match:
            continue
        line = match.group(1)
        amount = money(value if value not in (None, "") else "0")
        amount = amount if cents else whole(amount)
        if amount < 0 and line not in signed:
            raise refuse(' State Sheet', 'see message', f"{prefix} line {line} cannot be negative.", f"{prefix} line {line} cannot be negative.")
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


REQUIRED = inspect.Parameter.empty


def _expand(boxes):
    """"1 wages; 6a-6c other" -> [("1", "wages"), ("6a", "other"), ...]."""
    out = []
    for part in boxes.split(";"):
        line, _sep, words = " ".join(part.split()).partition(" ")
        if not line:
            continue
        match = re.fullmatch(r"(\d*)([a-z]?)-(\d*)([a-z]?)", line)
        if not match:
            names = [line]
        elif match.group(2):
            names = [match.group(1) + chr(c) for c in range(ord(match.group(2)), ord(match.group(4)) + 1)]
        else:
            names = [str(n) for n in range(int(match.group(1)), int(match.group(3)) + 1)]
        out += [(name, words) for name in names]
    return out


def sheet(code, prefix, boxes, signed="", cents=False, **extra):
    """Decorator for a schedule that is mostly boxes and totals.

    `boxes` lists the entered lines ("1 wages; 2a interest; 6a-6d other credits"); each becomes a parameter such as
    line_1_wages, so the state screen shows it. `signed` lists the lines that may be negative. `extra` adds parameters
    (REQUIRED or a default). The decorated function gets the {line: amount} dict and the extra values, and fills in the totals.
    """
    named = [(line, "line_" + line + "_" + re.sub(r"\W+", "_", words).strip("_").lower()) for line, words in _expand(boxes)]
    allowed = tuple(signed.split())
    kind = inspect.Parameter.KEYWORD_ONLY
    parameters = [inspect.Parameter(n, kind, default=d) for n, d in extra.items()]
    parameters += [inspect.Parameter(n, kind, default="0") for _line, n in named]
    parameters.append(inspect.Parameter("reviewed", kind, default=False))
    signature = inspect.Signature(parameters)

    def decorate(function):
        @functools.wraps(function)
        def run(**values):
            require_state_package(code)
            given = signature.bind(**values)
            given.apply_defaults()
            lines = entered(prefix, given.arguments, signed=allowed, cents=cents)
            result = function(lines, **{n: given.arguments[n] for n in extra})
            return lines if result is None else result
        run.__signature__ = signature
        return run
    return decorate


def span(lines, first, last):
    """Sum of the entered lines from `first` to `last`, in form order."""
    names = list(lines)
    return sum((lines[n] for n in names[names.index(first):names.index(last) + 1]), ZERO)


def at_most(prefix, lines, line, limit, why):
    if lines[line] > limit:
        raise refuse(' State Sheet', 'see message', f"{prefix} line {line} cannot be more than {limit:,} ({why}).", f"{prefix} line {line} cannot be more than {limit:,} ({why}).")
