"""Schedule G (Form 990) Part II (fundraising events) and Part III (gaming) arithmetic.

Source: Schedule G (Form 990) and instructions, Rev. 12-2024 (irs.gov/pub/irs-pdf/f990sg.pdf, i990sg.pdf; hashes in
data/irs-990-schedules-pdf-sha256.json). No 2025-named file is posted; this is the latest posting, to be confirmed
against the 2025 revision.
  Part II: line 3 = line 1 - line 2 per column; column (d) = (a) + (b) + (c); line 10 = lines 4-9 in column (d);
    line 11 = line 3 col (d) - line 10 ("if line 10 is more than line 3 ... enter it in parentheses", a negative);
  Part III: column (d) = (a) + (b) + (c); line 7 = lines 2-5 in column (d); line 8 = line 1 col (d) - line 7 (negative
    shown in parentheses).
Refused (ValueError): contributions above gross receipts, a negative entered amount, a missing line (enter 0), and an
unreviewed input set.
Not built: Part I fundraiser listing, Part III lines 9-16 (state licensing, operating data), Part IV, and the tie of
Part II/III totals to Form 990 Part VIII lines 1c, 8a, 8b and 9a-9c.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
COLS = ("a", "b", "c")


def _a(label, v):
    if v is None:
        raise refuse('Form 990', 'n/a', f"Schedule G {label} is missing; enter 0 if none.", f"Schedule G {label} is missing; enter 0 if none.")
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 990', 'n/a', f"Schedule G {label} cannot be negative.", f"Schedule G {label} cannot be negative.")
    return m


def part2(*, columns, reviewed):
    """columns: {"a","b","c"} -> {"line1","line2","line4".."line9"} amounts."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule G requires an explicitly reviewed input set.", "Schedule G requires an explicitly reviewed input set.")
    line3, tot = {}, {k: ZERO for k in ("1", "2", "4", "5", "6", "7", "8", "9")}
    for col in COLS:
        c = columns[col]
        vals = {k: _a(f"Part II line {k} column ({col})", c["line" + k]) for k in tot}
        if vals["2"] > vals["1"]:
            raise refuse('Form 990', 'n/a', f"Schedule G Part II column ({col}): contributions can't exceed gross receipts.", f"Schedule G Part II column ({col}): contributions can't exceed gross receipts.")
        line3[col] = vals["1"] - vals["2"]
        for k in tot:
            tot[k] += vals[k]
    line3_d = sum(line3.values(), ZERO)
    line10 = sum((tot[k] for k in ("4", "5", "6", "7", "8", "9")), ZERO)
    return {"line3": line3, "line3_total": line3_d, "line10": line10, "line11": line3_d - line10}


def part3(*, columns, reviewed):
    """columns: {"a","b","c"} -> {"line1","line2","line3","line4","line5"} amounts."""
    if reviewed is not True:
        raise refuse('Form 990', 'n/a', "Schedule G requires an explicitly reviewed input set.", "Schedule G requires an explicitly reviewed input set.")
    tot = {k: ZERO for k in ("1", "2", "3", "4", "5")}
    for col in COLS:
        for k in tot:
            tot[k] += _a(f"Part III line {k} column ({col})", columns[col]["line" + k])
    line7 = sum((tot[k] for k in ("2", "3", "4", "5")), ZERO)
    return {"line1_total": tot["1"], "line7": line7, "line8": tot["1"] - line7}
