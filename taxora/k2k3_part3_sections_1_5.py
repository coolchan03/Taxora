"""Schedule K-3 (Form 1065) 2025 Part III Section 1 (R&E expenses apportionment factors) and Section 5
(section 743(b) income adjustments): column and line totals and the Part II line 32 tie.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf Part III Sections 1
and 5; i1065sk3--2025.pdf (Section 1: "Exclusive apportionment with respect to total R&E expenses entered
on Part II, line 32"; line 1 gross receipts by SIC code and line 2 R&E by SIC code are reported by the
partner on Form 1118, Schedule H; Section 5 reports section 743(b) income adjustments by source, separate
category and class of gross income, already reflected in other parts of Schedule K-3).
    Section 1: columns (a) U.S. source, (b) foreign branch, (c) passive, (d) general, (e) other, (f)
    sourced by partner, and (g) total. Columns (a)-(f) are entered per cell; the printed total column
    (g) is the sum of columns (a) through (f). Line 1 gross receipts by SIC code A-F; line 2A R&E
    for activity performed in the United States and line 2B outside the United States, each by up to
    three SIC codes. The R&E expenses in line 2 (A and B, every SIC code and column) must add up to
    the Part II line 32 total (entered).
  Section 5: lines 1 (positive) and 2 (negative) with columns (a) U.S. source, (b) section 951A
    category, (c) foreign branch, (d) passive, (e) general, (f) other, (g) sourced by partner; (h) total =
    (a) + ... + (g) for each line.
Entries are per cell; zero must be entered. SIC codes are kept as four-digit strings and aren't looked up.

Refused (ValueError): a missing entry, a negative entry (adjustments are entered as magnitudes: line 2 is
already the negative adjustment), a malformed SIC code, a duplicate SIC code on one line, Section 1 line 2
that doesn't tie to Part II line 32, Reserved lines 3 and 4 with an amount, and an unreviewed input set.
Not built: classification of gross receipts or R&E into SIC codes, and the partner-level Form 1118
Schedule H allocation.
"""
import re
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
S1_COLUMNS = ("a", "b", "c", "d", "e", "f")
S1_TOTAL_COLUMN = "g"
S5_COLUMNS = ("a", "b", "c", "d", "e", "f", "g")
SIC = re.compile(r"\d{4}\Z")


def _amt(label, value):
    if value is None:
        raise refuse('K2K3 Part3 Sections 1 5', 'n/a', f"Missing K-3 Part III entry: {label}; enter 0.00 if none.", f"Missing K-3 Part III entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('K2K3 Part3 Sections 1 5', 'n/a', f"K-3 Part III {label} can't be negative.", f"K-3 Part III {label} can't be negative.")
    return amount


def _rows(label, rows, max_rows):
    if len(rows) > max_rows:
        raise refuse('K2K3 Part3 Sections 1 5', 'n/a', f"K-3 Part III Section 1 {label} allows at most {max_rows} SIC codes.", f"K-3 Part III Section 1 {label} allows at most {max_rows} SIC codes.")
    seen = set()
    out = []
    for r in rows:
        sic = r.get("sic")
        if not isinstance(sic, str) or not SIC.fullmatch(sic):
            raise refuse('K2K3 Part3 Sections 1 5', 'n/a', f"K-3 Part III Section 1 {label}: SIC code must be four digits.", f"K-3 Part III Section 1 {label}: SIC code must be four digits.")
        if sic in seen:
            raise refuse('K2K3 Part3 Sections 1 5', 'n/a', f"K-3 Part III Section 1 {label}: SIC code {sic} is listed twice.", f"K-3 Part III Section 1 {label}: SIC code {sic} is listed twice.")
        seen.add(sic)
        cols = r.get("columns") or {}
        if set(cols) != set(S1_COLUMNS):
            raise refuse('K2K3 Part3 Sections 1 5', 'n/a', f"K-3 Part III Section 1 {label} {sic}: enter columns (a) through (f).", f"K-3 Part III Section 1 {label} {sic}: enter columns (a) through (f).")
        vals = {c: _amt(f"{label} {sic} ({c})", cols[c]) for c in S1_COLUMNS}
        vals[S1_TOTAL_COLUMN] = sum((vals[c] for c in S1_COLUMNS), ZERO)
        out.append({"sic": sic, "columns": vals})
    return out


def _total(rows):
    vals = {c: sum((r["columns"][c] for r in rows), ZERO) for c in S1_COLUMNS}
    vals[S1_TOTAL_COLUMN] = sum((vals[c] for c in S1_COLUMNS), ZERO)
    return vals


def section1(*, gross_receipts, rd_us, rd_foreign, part2_line32_total, reviewed):
    """gross_receipts: up to 6 SIC rows (A-F); rd_us, rd_foreign: up to 3 SIC rows each."""
    if reviewed is not True:
        raise refuse('K2K3 Part3 Sections 1 5', 'n/a', "K-3 Part III Section 1 requires an explicitly reviewed input set.", "K-3 Part III Section 1 requires an explicitly reviewed input set.")
    l1 = _rows("line 1", gross_receipts, 6)
    a = _rows("line 2A", rd_us, 3)
    b = _rows("line 2B", rd_foreign, 3)
    ta, tb = _total(a), _total(b)
    line2_total = ta[S1_TOTAL_COLUMN] + tb[S1_TOTAL_COLUMN]
    if line2_total != _amt("Part II line 32 total", part2_line32_total):
        raise refuse('K2K3 Part3 Sections 1 5', '2', "K-3 Part III Section 1 line 2 (A and B) must add up to the Part II line 32 "
                         "total.", "K-3 Part III Section 1 line 2 (A and B) must add up to the Part II line 32 "
                         "total.")
    return {"line1_rows": l1, "line2A_rows": a, "line2B_rows": b,
            "line1_by_column": _total(l1), "line2A_by_column": ta, "line2B_by_column": tb,
            "line2_total": line2_total}


def section5(*, positive, negative, reserved_3="0", reserved_4="0", reviewed):
    """positive/negative: {column a-g: amount}, the 743(b) adjustments (lines 1 and 2)."""
    if reviewed is not True:
        raise refuse('K2K3 Part3 Sections 1 5', 'n/a', "K-3 Part III Section 5 requires an explicitly reviewed input set.", "K-3 Part III Section 5 requires an explicitly reviewed input set.")
    for label, v in (("line 3", reserved_3), ("line 4", reserved_4)):
        if _amt(f"Section 5 reserved {label}", v) != ZERO:
            raise refuse('K2K3 Part3 Sections 1 5', 'n/a', f"K-3 Part III Section 5 {label} is reserved for future use; enter 0.", f"K-3 Part III Section 5 {label} is reserved for future use; enter 0.")
    out = {}
    for name, cols in (("1", positive), ("2", negative)):
        if set(cols) != set(S5_COLUMNS):
            raise refuse('K2K3 Part3 Sections 1 5', 'n/a', "K-3 Part III Section 5 needs columns (a) through (g).", "K-3 Part III Section 5 needs columns (a) through (g).")
        vals = {c: _amt(f"Section 5 line {name} ({c})", cols[c]) for c in S5_COLUMNS}
        out[name] = {**vals, "h": sum(vals.values(), ZERO)}
    return out
