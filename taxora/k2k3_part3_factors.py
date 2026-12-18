"""Schedule K-3 (Form 1065) 2025 Part III Section 2 (interest expense apportionment factors) and
Section 3 (FDII apportionment factors): arithmetic for line 6a and the column totals.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf Part III
  Section 2 lines 1-8 (6a = lines 1 + 2 minus lines 3, 4 and 5; 6b, 6c, 6d are parts of 6a) and
  Section 3 lines 1-4, with columns (a) U.S. source, (b) foreign branch / passive, (c) general /
  passive, (d) other category, (e) sourced by partner (Section 2), (f) total.

Column (g)/(f) totals are the sum of the category columns for each line (every factor here is
additive across categories). Entries are per category; zero must be entered.

Refused (ValueError): negative entries (except none are signed here), a missing entry, a 6b-6d
amount above 6a, and an unreviewed input set.
Not built here: Section 1 (R&E gross receipts by SIC code and R&E expenses), and Section 5
(section 743(b) adjustments), which the partnership's detail must supply.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
S2_INPUTS = ("1", "2", "3", "4", "5", "6b", "6c", "6d", "7", "8")
S3_INPUTS = ("1", "2", "3", "4")
COLUMNS = ("a", "b", "c", "d", "e", "f")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing K-3 Part III entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise ValueError(f"K-3 Part III {label} can't be negative.")
    return amount


def section2(*, columns, reviewed):
    """columns: {"a": {line: amount}, ...}. Returns per-column line 6a and column totals."""
    if reviewed is not True:
        raise ValueError("K-3 Part III Section 2 requires an explicitly reviewed input set.")
    if set(columns) != set(COLUMNS):
        raise ValueError("K-3 Part III Section 2 needs columns (a) through (f).")
    out = {}
    for col in COLUMNS:
        vals = {k: _amt(f"Section 2 ({col}) line {k}", columns[col].get(k)) for k in S2_INPUTS}
        l6a = vals["1"] + vals["2"] - (vals["3"] + vals["4"] + vals["5"])
        if l6a < ZERO:
            raise ValueError(f"K-3 Part III Section 2 ({col}) line 6a is negative.")
        for k in ("6b", "6c", "6d"):
            if vals[k] > l6a:
                raise ValueError(f"K-3 Part III Section 2 ({col}) line {k} is more than line 6a.")
        out[col] = {**vals, "6a": l6a}
    total = {}
    for k in S2_INPUTS + ("6a",):
        total[k] = sum((out[c][k] for c in COLUMNS), ZERO)
    return {"columns": out, "total": total}


def section3(*, columns, reviewed):
    """Section 3 FDII factors lines 1-4 per category, with the total (f) per line."""
    if reviewed is not True:
        raise ValueError("K-3 Part III Section 3 requires an explicitly reviewed input set.")
    if set(columns) != set(COLUMNS[:5]):
        raise ValueError("K-3 Part III Section 3 needs columns (a) through (e).")
    out = {}
    for col in COLUMNS[:5]:
        out[col] = {k: _amt(f"Section 3 ({col}) line {k}", columns[col].get(k)) for k in S3_INPUTS}
    total = {k: sum((out[c][k] for c in COLUMNS[:5]), ZERO) for k in S3_INPUTS}
    return {"columns": out, "total": total}
