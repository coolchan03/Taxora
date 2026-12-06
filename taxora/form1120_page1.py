"""Form 1120 (2025) page 1, lines 1a through 30: income, deductions and taxable income.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1120 (references/federal/irs/2025/f1120--2025.pdf), U.S.
  government work. Captions are reused from taxora/form1120_print.py, which was checked against that PDF.
- OpenTaxSolver has no Form 1120 code; nothing is copied from it.

Arithmetic, as printed:
  1c  = 1a - 1b
  3   = 1c - 2
  11  = 3 + 4 + 5 + 6 + 7 + 8 + 9 + 10
  27  = 12 + 13 + ... + 26
  28  = 11 - 27
  29c = 29a + 29b
  30  = 28 - 29c

Rules:
- Every input line printed on page 1 must be entered explicitly, using 0.00 for "none". A blank input is never
  treated as zero: the dependent totals are left None and the line is named in `incomplete`.
- Line 19 (charitable contributions) is an input here; the 10%-of-taxable-income limit is not applied in this
  module and is not built yet.
- The 80% NOL limit on line 29a is not applied here; form1120_chain.compute applies it. Line 31 onward (tax) is
  outside this module.
"""
from decimal import Decimal

from taxora.money import money

INPUT_LINES = ("1a", "1b", "2", "4", "5", "6", "7", "8", "9", "10",
               "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26",
               "29a", "29b")
COMPUTED_LINES = ("1c", "3", "11", "27", "28", "29c", "30")
INCOME_ADDED_TO_11 = ("4", "5", "6", "7", "8", "9", "10")
DEDUCTIONS_IN_27 = ("12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26")


class Page1Error(ValueError):
    """Raised for a line that is not on page 1 of Form 1120."""


def _m(value):
    return money(value) if isinstance(value, str) else money(str(value))


def _sum(values, keys):
    """Return the sum of keys, or None if any key is missing; the missing keys are reported by the caller."""
    total = Decimal("0.00")
    for k in keys:
        if values.get(k) is None:
            return None
        total += _m(values[k])
    return total


def compute_page1(values):
    """Return (lines, incomplete). lines maps printed keys to Decimal or None; incomplete lists missing inputs."""
    known = set(INPUT_LINES)
    for k in values:
        if k not in known:
            raise Page1Error(f"Form 1120 page 1 line {k!r} is not an input line of this module.")
    incomplete = [k for k in INPUT_LINES if values.get(k) is None]
    out = {}
    out["1c"] = None if values.get("1a") is None or values.get("1b") is None else _m(values["1a"]) - _m(values["1b"])
    out["3"] = None if out["1c"] is None or values.get("2") is None else out["1c"] - _m(values["2"])
    income = _sum(values, INCOME_ADDED_TO_11)
    out["11"] = None if out["3"] is None or income is None else out["3"] + income
    out["27"] = _sum(values, DEDUCTIONS_IN_27)
    out["28"] = None if out["11"] is None or out["27"] is None else out["11"] - out["27"]
    out["29c"] = None if values.get("29a") is None or values.get("29b") is None \
        else _m(values["29a"]) + _m(values["29b"])
    out["30"] = None if out["28"] is None or out["29c"] is None else out["28"] - out["29c"]
    return out, incomplete
