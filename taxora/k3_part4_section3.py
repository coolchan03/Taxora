"""Schedule K-3 (Form 1065) 2025: Part IV Section 3, lines 13-16 (interest and R&E apportionment
for Form 8993) (taxora/k3_part4_section3.py).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf (Part IV Section 3,
page 10; the printed grid has columns (a) DEI, (b) FDDEI and (c) Total on lines 13-15, a grey cell for
13C in columns (a) and (b), and one amount per SIC row on line 16) and i1065s23--2025.pdf (Section 3
instructions, "Line 13" through "Line 16").

Rules taken from the pinned form and instructions:
  13A, 13B  Interest expense specifically allocable (Regs 1.861-10(e) and 1.861-10T). Columns (a), (b), (c).
  13C       Other interest expense: all interest not on 13A or 13B. Column (c) only (the form greys out
            (a) and (b)). Not negative.
  Line 13 includes excess business interest expense under section 163(j)(4) (instructions, Line 13).
  The Total column (c) is not a sum of (a) and (b): the instructions say it refers to the partnership's
  own line total. So (c) is an entry, not a formula, and nothing ties (a)+(b) to (c).
  14A  Total average value of assets (inside basis). Not negative.
  14B  Sections 734(b) and 743(b) adjustments, average value. Signed (an adjustment can reduce assets).
  14C  Assets attracting directly allocable interest under Regs 1.861-10(e). Not negative.
  14D  Other assets attracting directly allocable interest under Regs 1.861-10T. Not negative.
  14E  Assets excluded from the apportionment formula (section 864(e)(3)). Not negative.
  14F  = (14A + 14B) - (14C + 14D + 14E), computed in each column (a), (b) and (c) on the entries in
       that column. Refused if below zero (an asset base cannot be negative).
  15A-15C  Gross receipts by SIC code: column (a) DEI, (b) FDDEI, (c) total partnership gross receipts.
       The SIC code is a three-digit code (instructions: "three-digit SIC code"). A row with an amount
       needs a code; a row with no code must have all zeros. Not negative.
  16A-16C  R&E expenses by SIC code: one amount per row. Same SIC rule. Not negative.
  Lines 13 and 16 are the interest and R&E that Section 1 line 2c and Section 2 line 11 are described
  as excluding; the instructions give no formula linking them, so none is asserted here.

Not built: the apportionment itself (the partner allocates and apportions under Regs 1.861-8 to
1.861-17 and 1.861-9T), the choice of tax book value or alternative tax book value, the partner's share
on Schedule K-3, and any check that an SIC code on line 15 matches one on line 16 (not stated in the
pinned instructions).

Refused (ValueError): an unreviewed input set, a missing or unknown line or column, an amount in 13C
columns (a) or (b), a negative entry on a line that is not signed, 14F below zero, a non-three-digit SIC
code on a row with an amount, a blank entry.
"""
import re
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
COLUMNS = ("a", "b", "c")
ROWS_13 = ("13A", "13B")
ROW_13C = "13C"
LINES_14 = ("14A", "14B", "14C", "14D", "14E")
SIGNED_14 = frozenset({"14B"})
ROWS_15 = ("15A", "15B", "15C")
ROWS_16 = ("16A", "16B", "16C")
SIC_PATTERN = re.compile(r"[0-9]{3}")
EXPECTED = {
    **{r: None for r in ROWS_13},
    ROW_13C: None,
    **{r: None for r in LINES_14},
    **{r: None for r in ROWS_15},
    **{r: None for r in ROWS_16},
}


def _amt(label, value, *, signed=False):
    if value is None:
        raise refuse('K3 Part4 Section3', 'n/a', f"Missing K-3 Part IV Section 3 entry: {label}; enter 0.00 if none.", f"Missing K-3 Part IV Section 3 entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO and not signed:
        raise refuse('K3 Part4 Section3', 'n/a', f"K-3 Part IV Section 3 {label} can't be negative.", f"K-3 Part IV Section 3 {label} can't be negative.")
    return amount


def _sic(label, row, amounts_present):
    code = row.get("sic")
    if code is None or code == "":
        if amounts_present:
            raise refuse('K3 Part4 Section3', 'n/a', f"K-3 Part IV Section 3 {label} has an amount and needs a three-digit SIC code.", f"K-3 Part IV Section 3 {label} has an amount and needs a three-digit SIC code.")
        return ""
    code = str(code).strip()
    if not SIC_PATTERN.fullmatch(code):
        raise refuse('K3 Part4 Section3', 'n/a', f"K-3 Part IV Section 3 {label}: SIC code must be three digits.", f"K-3 Part IV Section 3 {label}: SIC code must be three digits.")
    return code


def part4_section3(*, lines, reviewed):
    """lines: {
        "13A": {"a", "b", "c"}, "13B": {"a", "b", "c"}, "13C": {"c"},
        "14A".."14E": {"a", "b", "c"},
        "15A".."15C": {"sic", "a", "b", "c"},
        "16A".."16C": {"sic", "amount"},
    }
    Returns the same keys with computed 14F per column {"a","b","c"}.
    """
    if reviewed is not True:
        raise refuse('K3 Part4 Section3', 'n/a', "K-3 Part IV Section 3 requires an explicitly reviewed input set.", "K-3 Part IV Section 3 requires an explicitly reviewed input set.")
    unknown = sorted(set(lines) - set(EXPECTED))
    if unknown:
        raise refuse('K3 Part4 Section3', '13', f"K-3 Part IV Section 3 has no line {', '.join(unknown)}; use lines 13-16.", f"K-3 Part IV Section 3 has no line {', '.join(unknown)}; use lines 13-16.")
    missing = [k for k in EXPECTED if k not in lines]
    if missing:
        raise refuse('K3 Part4 Section3', 'see message', f"K-3 Part IV Section 3 is missing lines {', '.join(missing)}. Enter 0.00 if none.", f"K-3 Part IV Section 3 is missing lines {', '.join(missing)}. Enter 0.00 if none.")

    out = {}

    for row in ROWS_13:
        cells = lines[row]
        _check_columns(row, cells, COLUMNS)
        out[row] = {c: _amt(f"line {row} ({c})", cells[c]) for c in COLUMNS}

    c13 = lines[ROW_13C]
    _check_columns(ROW_13C, c13, ("c",))
    out[ROW_13C] = {"c": _amt(f"line {ROW_13C} (c)", c13["c"])}

    for row in LINES_14:
        cells = lines[row]
        _check_columns(row, cells, COLUMNS)
        out[row] = {
            c: _amt(f"line {row} ({c})", cells[c], signed=row in SIGNED_14) for c in COLUMNS
        }

    for c in COLUMNS:
        f = (out["14A"][c] + out["14B"][c]) - (out["14C"][c] + out["14D"][c] + out["14E"][c])
        if f < ZERO:
            raise refuse('K3 Part4 Section3', '14F', f"K-3 Part IV line 14F ({c}) is below zero; check lines 14A-14E.", f"K-3 Part IV line 14F ({c}) is below zero; check lines 14A-14E.")
    out["14F"] = {
        c: (out["14A"][c] + out["14B"][c]) - (out["14C"][c] + out["14D"][c] + out["14E"][c])
        for c in COLUMNS
    }

    for row in ROWS_15:
        cells = lines[row]
        if not isinstance(cells, dict) or set(cells) != {"sic", *COLUMNS}:
            raise refuse('K3 Part4 Section3', 'see message', f"K-3 Part IV Section 3 line {row}: enter SIC code and columns (a), (b) and (c).", f"K-3 Part IV Section 3 line {row}: enter SIC code and columns (a), (b) and (c).")
        amounts = {c: _amt(f"line {row} ({c})", cells[c]) for c in COLUMNS}
        present = any(v != ZERO for v in amounts.values())
        out[row] = {"sic": _sic(f"line {row}", cells, present), **amounts}

    for row in ROWS_16:
        cells = lines[row]
        if not isinstance(cells, dict) or set(cells) != {"sic", "amount"}:
            raise refuse('K3 Part4 Section3', 'see message', f"K-3 Part IV Section 3 line {row}: enter SIC code and amount.", f"K-3 Part IV Section 3 line {row}: enter SIC code and amount.")
        amount = _amt(f"line {row}", cells["amount"])
        out[row] = {"sic": _sic(f"line {row}", cells, amount != ZERO), "amount": amount}

    return out


def _check_columns(row, cells, columns):
    if not isinstance(cells, dict) or set(cells) != set(columns):
        wanted = ", ".join(f"({c})" for c in columns)
        raise refuse('K3 Part4 Section3', 'see message', f"K-3 Part IV Section 3 line {row}: enter columns {wanted}.", f"K-3 Part IV Section 3 line {row}: enter columns {wanted}.")
