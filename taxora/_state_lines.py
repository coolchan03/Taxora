"""Shared input helpers for state return modules. Not a state module and has no public entry point."""
import inspect
from decimal import Decimal, ROUND_HALF_UP

from taxora.entry_state_tables import record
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
    if isinstance(v, str) and v.strip().isdigit():        # typed on a screen
        v = int(v)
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


def detail(prefix, label, value, allowed, out, suffix="", negative=()):
    """A typed total, or {line: amount} for the form lines `allowed`. Each given line is stored in `out`; returns the total.

    Lines named in `negative` may be losses."""
    if not isinstance(value, dict):
        return nonneg(prefix, "line " + label, value)
    total = ZERO
    for line, amount in value.items():
        line = str(line).lower().removeprefix("line").strip(" _")
        if line not in allowed:
            raise ValueError(f"{prefix} {label} has no line {line}; use {', '.join(allowed)}.")
        out[line + suffix] = signed(amount) if line in negative else nonneg(prefix, "line " + line, amount)
        total += out[line + suffix]
    return total


def ratio(top, bottom, places=4, cap=False):
    """top / bottom rounded half up; 0 when the top is not positive, 1 when only the bottom is not positive."""
    if top <= 0:
        return ZERO
    if bottom <= 0:
        return Decimal(1)
    out = (top / bottom).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return min(out, Decimal(1)) if cap else out


def form_lines(text):
    """"1 Wages; 2 Taxable interest" -> screen boxes named 1 and 2 (taxora/entry_state_tables.py)."""
    pairs = [item.strip().split(" ", 1) for item in text.split(";")]
    return record(*((name, f"Line {name}: {title}") for name, title in pairs))


def with_parameters(function, inner, drop=()):
    """The signature of `function` with its **rest replaced by the parameters of `inner` it passes on, so the screen shows every box."""
    own = [p for p in inspect.signature(function).parameters.values() if p.kind is not p.VAR_KEYWORD]
    names = {p.name for p in own} | set(drop)
    passed = [p.replace(kind=p.KEYWORD_ONLY) for p in inspect.signature(inner).parameters.values() if p.name not in names]
    last = [p for p in own if p.name == "reviewed"]
    return inspect.Signature([p for p in own if p.name != "reviewed"] + passed + last)
