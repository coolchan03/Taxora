"""Schedule K-3 (Form 1065) 2025 Part III Section 2 (interest expense apportionment factors) and
Section 3 (FDII apportionment factors): arithmetic for line 6a and the printed Total column.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf page 7 Part III
  Section 2 lines 1-8, columns (a) U.S. source, (b) foreign branch category income, (c) passive
  category income, (d) general category income, (e) other category income (category code), (f) sourced
  by partner, and (g) total; line 6a = lines 1 + 2 minus lines 3, 4 and 5; lines 6b, 6c and 6d are
  parts of line 6a and cannot exceed it.
  Section 3 lines 1-4, columns (a) U.S. source, (b) passive category income, (c) general category
  income, (d) other category income (category code), (e) sourced by partner, and (f) total.

Columns (a)-(f) are entered per cell; the printed total column ((g) in Section 2, (f) in Section 3)
is the sum of the entered category columns for each line. Zero must be entered; missing cells are
refused. Amounts are non-negative dollars and cents; negative line 6a is refused.

Refused (ValueError): an unreviewed input set, a missing column, a missing cell, a negative entry, a
6b-6d amount above line 6a, or a wrong set of columns.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
S2_INPUTS = ("1", "2", "3", "4", "5", "6b", "6c", "6d", "7", "8")
S3_INPUTS = ("1", "2", "3", "4")
S2_INPUT_COLUMNS = ("a", "b", "c", "d", "e", "f")
S2_TOTAL_COLUMN = "g"
S3_INPUT_COLUMNS = ("a", "b", "c", "d", "e")
S3_TOTAL_COLUMN = "f"


def _amt(label, value):
    if value is None:
        raise refuse('K2K3 Part3 Factors', 'n/a', f"Missing K-3 Part III entry: {label}; enter 0.00 if none.", f"Missing K-3 Part III entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('K2K3 Part3 Factors', 'n/a', f"K-3 Part III {label} can't be negative.", f"K-3 Part III {label} can't be negative.")
    return amount


def _columns(values, expected, label):
    if not isinstance(values, dict) or set(values) != set(expected):
        raise refuse('K2K3 Part3 Factors', 'n/a', f"K-3 Part III {label} needs columns ({', '.join(expected)}).", f"K-3 Part III {label} needs columns ({', '.join(expected)}).")
    return values


def section2(*, columns, reviewed):
    """columns: {"a": {line: amount}, ...} through (f). Returns per-column line 6a and the
    per-line total column (g), which is the sum of columns (a) through (f)."""
    if reviewed is not True:
        raise refuse('K2K3 Part3 Factors', 'n/a', "K-3 Part III Section 2 requires an explicitly reviewed input set.", "K-3 Part III Section 2 requires an explicitly reviewed input set.")
    cols = _columns(columns, S2_INPUT_COLUMNS, "Section 2")
    out = {}
    for col in S2_INPUT_COLUMNS:
        vals = cols[col]
        if not isinstance(vals, dict) or set(vals) != set(S2_INPUTS):
            raise refuse('K2K3 Part3 Factors', '1', f"K-3 Part III Section 2 ({col}): enter lines 1-5, 6b-6d, 7 and 8.", f"K-3 Part III Section 2 ({col}): enter lines 1-5, 6b-6d, 7 and 8.")
        a = {k: _amt(f"Section 2 ({col}) line {k}", vals[k]) for k in S2_INPUTS}
        l6a = a["1"] + a["2"] - (a["3"] + a["4"] + a["5"])
        if l6a < ZERO:
            raise refuse('K2K3 Part3 Factors', '6a', f"K-3 Part III Section 2 ({col}) line 6a is negative.", f"K-3 Part III Section 2 ({col}) line 6a is negative.")
        for k in ("6b", "6c", "6d"):
            if a[k] > l6a:
                raise refuse('K2K3 Part3 Factors', '6a', f"K-3 Part III Section 2 ({col}) line {k} is more than line 6a.", f"K-3 Part III Section 2 ({col}) line {k} is more than line 6a.")
        a["6a"] = l6a
        out[col] = a
    out[S2_TOTAL_COLUMN] = {
        k: sum((out[c][k] for c in S2_INPUT_COLUMNS), ZERO) for k in S2_INPUTS + ("6a",)
    }
    for k in ("6b", "6c", "6d"):
        if out[S2_TOTAL_COLUMN][k] > out[S2_TOTAL_COLUMN]["6a"]:
            raise refuse('K2K3 Part3 Factors', '6a', f"K-3 Part III Section 2 total column line {k} is more than line 6a.", f"K-3 Part III Section 2 total column line {k} is more than line 6a.")
    return {"columns": out, "total": dict(out[S2_TOTAL_COLUMN])}


def section3(*, columns, reviewed):
    """Section 3 FDII factors lines 1-4 for columns (a)-(e); column (f) total is the sum for
    each line."""
    if reviewed is not True:
        raise refuse('K2K3 Part3 Factors', 'n/a', "K-3 Part III Section 3 requires an explicitly reviewed input set.", "K-3 Part III Section 3 requires an explicitly reviewed input set.")
    cols = _columns(columns, S3_INPUT_COLUMNS, "Section 3")
    out = {}
    for col in S3_INPUT_COLUMNS:
        vals = cols[col]
        if not isinstance(vals, dict) or set(vals) != set(S3_INPUTS):
            raise refuse('K2K3 Part3 Factors', '1', f"K-3 Part III Section 3 ({col}): enter lines 1 through 4.", f"K-3 Part III Section 3 ({col}): enter lines 1 through 4.")
        out[col] = {k: _amt(f"Section 3 ({col}) line {k}", vals[k]) for k in S3_INPUTS}
    out[S3_TOTAL_COLUMN] = {
        k: sum((out[c][k] for c in S3_INPUT_COLUMNS), ZERO) for k in S3_INPUTS
    }
    return {"columns": out, "total": dict(out[S3_TOTAL_COLUMN])}
