"""Shared input helpers for state return modules. Not a state module and has no public entry point."""
import inspect
from decimal import Decimal, ROUND_HALF_UP

from taxora.entry_state_tables import record
from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal(0)


def whole(v):
    """Round to whole dollars: under 50 cents drops, 50 cents and over rounds up."""
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def signed(v):
    return whole(money(v))


def nonneg(prefix, label, v):
    m = whole(money(v))
    if m < 0:
        raise refuse(' State Lines', 'n/a', f"{prefix} {label} cannot be negative.", f"{prefix} {label} cannot be negative.")
    return m


def count(prefix, label, v, maximum=99):
    if isinstance(v, str) and v.strip().isdigit():        # typed on a screen
        v = int(v)
    if type(v) is not int or not 0 <= v <= maximum:
        raise refuse(' State Lines', 'n/a', f"{prefix} {label} must be a whole number from 0 to {maximum}.", f"{prefix} {label} must be a whole number from 0 to {maximum}.")
    return v


def status(prefix, value, allowed):
    if value not in allowed:
        raise refuse(' State Lines', 'n/a', f"{prefix} filing status must be one of " + ", ".join(allowed) + ".", f"{prefix} filing status must be one of " + ", ".join(allowed) + ".")


def gate_inputs(prefix, reviewed, part_year_or_nonresident):
    if not reviewed:
        raise refuse(' State Lines', 'n/a', f"{prefix} input must be reviewed.", f"{prefix} input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse(' State Lines', 'n/a', f"{prefix} part-year and nonresident returns are not supported.", f"{prefix} part-year and nonresident returns are not supported.")


def detail(prefix, label, value, allowed, out, suffix="", negative=()):
    """A typed total, or {line: amount} for the form lines `allowed`. Each given line is stored in `out`; returns the total.

    Lines named in `negative` may be losses."""
    if not isinstance(value, dict):
        return nonneg(prefix, "line " + label, value)
    total = ZERO
    for line, amount in value.items():
        line = str(line).lower().removeprefix("line").strip(" _")
        if line not in allowed:
            raise refuse(' State Lines', 'see message', f"{prefix} {label} has no line {line}; use {', '.join(allowed)}.", f"{prefix} {label} has no line {line}; use {', '.join(allowed)}.")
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


class Sheet(dict):
    """Form lines by name; a line never given or computed counts as zero in the sums but is not stored."""

    def __init__(self, prefix, pre=""):
        super().__init__()
        self.prefix, self.pre = prefix, pre

    def __call__(self, line):
        return self.get(self.pre + line, ZERO)

    def typed(self, table, positive="", losses="", label="line"):
        """Store a {line: amount} entry; `losses` names the lines that may be negative."""
        signs = {**dict.fromkeys(positive.split(), False), **dict.fromkeys(losses.split(), True)}
        for line, amount in (table or dict()).items():
            line = str(line)
            if line not in signs:
                raise refuse(' State Lines', 'n/a', f"{self.prefix} has no typed {label} {line} there.", f"{self.prefix} has no typed {label} {line} there.")
            self[self.pre + line] = signed(amount) if signs[line] else nonneg(self.prefix, f"{label} {line}", amount)
        return self

    def columns(self, table, allowed, losses=()):
        """Store a {line: {column: amount}} entry as line+column; `allowed` maps each line to its columns."""
        for line, row in (table or dict()).items():
            for column, amount in row.items():
                if column not in allowed.get(str(line), ""):
                    raise refuse(' State Lines', 'see message', f"{self.prefix} line {line} has no typed column {str(column).upper()}.", f"{self.prefix} line {line} has no typed column {str(column).upper()}.")
                self[f"{self.pre}{line}{column}"] = signed(amount) if str(line) in losses else nonneg(self.prefix, f"line {line}", amount)
        return self

    def total(self, line, terms, least=None):
        """line = the sum of `terms` ("1 2 -3"; a:b is a run of whole-numbered lines), not below `least`."""
        out = ZERO
        for term in terms.split():
            sign, term = (-1, term[1:]) if term[0] == "-" else (1, term)
            first, _, last = term.partition(":")
            for name in ([str(i) for i in range(int(first), int(last) + 1)] if last else [first]):
                out += sign * self(name)
        self[self.pre + line] = out if least is None else max(out, Decimal(least))
        return self[self.pre + line]


def split(total, weights, percent):
    """Share `total` by weight: [(percent, amount)], percent() rounding each percentage; the largest share takes what rounding leaves."""
    pool = sum(weights, ZERO)
    out = [(percent(w * 100 / pool), whole(total * percent(w * 100 / pool) / 100)) for w in weights] if pool else []
    if out:
        big = weights.index(max(weights))
        rest = [pair for i, pair in enumerate(out) if i != big]
        out[big] = (100 - sum((p for p, _ in rest), ZERO), total - sum((a for _, a in rest), ZERO))
    return out
