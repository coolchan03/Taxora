"""Schedule K-3 (Form 1065) 2025: Part IV Section 2, lines 9 through 12, the FDDEI gross receipts,
COGS and deductions by column, with column (d) totals (taxora/k3_part4_section2.py).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf (Part IV Section 2,
page 10) and i1065s23--2025.pdf (Partnership Instructions for Schedules K-2 and K-3, "Section 2 -
Information To Determine Foreign-Derived Deduction Eligible Income (FDDEI) on Form 8993", lines 9-12).
  Columns: (a) foreign-derived income from all sales of general property, (b) from all sales of
    intangible property, (c) from all services, (d) total = (a) + (b) + (c) (the form's own words:
    "add columns (a) through (c)").
  Line 9 gross receipts, line 10 COGS, line 11 allocable deductions, line 12 other apportioned deductions.
  The instructions say the total column is not a sum of DEI and FDDEI; this module only adds the three
  FDDEI columns on each line.

Not built here (fail closed elsewhere): Part IV Section 1 (lines 1-8, DEI and QBAI), Section 3 (lines 13-16,
interest and R&E apportionment), the tie between line 11 and Section 3 lines 13 and 16 that the instructions
describe, the partner's share of these lines on Schedule K-3, and the Form 8993 computation.

Refused (ValueError): an unreviewed input set, a missing column or line, a line that is not 9-12, a
negative entry, a non-numeric entry.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
LINES = ("9", "10", "11", "12")
COLUMNS = ("a", "b", "c")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing K-3 Part IV Section 2 entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise ValueError(f"K-3 Part IV Section 2 {label} can't be negative.")
    return amount


def part4_section2(*, lines, reviewed):
    """lines: {"9": {"a": x, "b": x, "c": x}, "10": {...}, "11": {...}, "12": {...}}.

    Returns {line: {"a", "b", "c", "d"}} with d = a + b + c for each line.
    """
    if reviewed is not True:
        raise ValueError("K-3 Part IV Section 2 requires an explicitly reviewed input set.")
    if set(lines) != set(LINES):
        raise ValueError("K-3 Part IV Section 2 needs lines 9, 10, 11 and 12 (not 1-8 or 13-16).")
    out = {}
    for line in LINES:
        row = lines[line]
        if not isinstance(row, dict) or set(row) != set(COLUMNS):
            raise ValueError(f"K-3 Part IV Section 2 line {line}: enter columns (a), (b) and (c).")
        cells = {c: _amt(f"line {line} ({c})", row[c]) for c in COLUMNS}
        out[line] = {**cells, "d": cells["a"] + cells["b"] + cells["c"]}
    return out
