"""Schedule K-3 (Form 1065) 2025: arithmetic of Part IV Section 3 (line 14F), Part IX Section 2 (line 19,
column c) and Part X (lines 21, 24 and 25).

Sources (pinned, verified against data/irs-2025-pdf-sha256.json): f1065sk3--2025.pdf and
i1065sk3--2025.pdf ("Line 19, column (c). Total base erosion tax benefits").
  Part IV Section 3: 14F = (14A + 14B) - (14C + 14D + 14E), for each of columns (a) DEI and (b) FDDEI.
  Part IX Section 2, column (c): 19 = (sum of lines 7 through 16) - (line 17 + line 18). Lines 6, 20, 21,
    22 are reserved; line 10 is entered as 10a + 10b and line 14 as 14a + 14b, each entered separately.
  Part X Section 1 line 21 = sum of lines 1 through 20; Section 2 line 24 = sum of lines 1 through 23;
    line 25 = line 21 minus line 24; per column (a) total, (b) partner determination, (c) ECI U.S. source,
    (d) ECI foreign source, (e) non-ECI U.S. source (FDAP), (f) non-ECI U.S. source (other), (g) non-ECI
    foreign source. Each column is totaled on its own; no tie between column (a) and the rest is asserted
    because the form doesn't say (b) is part of (a).
Reserved lines must be 0. Entries are per cell, zero explicit. Part X line 25 can be a loss.

Refused (ValueError): a missing entry, negative entries, line 14F below zero, line 19 below zero, a
reserved line with an amount, an unknown line or column, an unreviewed input set.
Not built: Parts V, VI, VII, VIII, XI, XII and XIII (information reporting without a form arithmetic, or
dependent on the foreign corporation detail), and the Section 2 (Part IV) FDDEI arithmetic.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
P10_COLUMNS = ("a", "b", "c", "d", "e", "f", "g")


def _amt(label, value):
    if value is None:
        raise refuse('K3 Parts 4 9 10', 'n/a', f"Missing K-3 entry: {label}; enter 0.00 if none.", f"Missing K-3 entry: {label}; enter 0.00 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < ZERO:
        raise refuse('K3 Parts 4 9 10', 'n/a', f"K-3 {label} can't be negative.", f"K-3 {label} can't be negative.")
    return amount


def part4_line14(*, columns, reviewed):
    """columns: {"a": {"14A".."14E"}, "b": {...}} -> 14F per column."""
    if reviewed is not True:
        raise refuse('K3 Parts 4 9 10', 'n/a', "K-3 Part IV requires an explicitly reviewed input set.", "K-3 Part IV requires an explicitly reviewed input set.")
    if set(columns) != {"a", "b"}:
        raise refuse('K3 Parts 4 9 10', 'n/a', "K-3 Part IV Section 3 needs columns (a) DEI and (b) FDDEI.", "K-3 Part IV Section 3 needs columns (a) DEI and (b) FDDEI.")
    out = {}
    for col, v in columns.items():
        g = {k: _amt(f"Part IV line {k} ({col})", v.get(k)) for k in ("14A", "14B", "14C", "14D", "14E")}
        l14f = (g["14A"] + g["14B"]) - (g["14C"] + g["14D"] + g["14E"])
        if l14f < ZERO:
            raise refuse('K3 Parts 4 9 10', '14F', f"K-3 Part IV line 14F ({col}) is below zero.", f"K-3 Part IV line 14F ({col}) is below zero.")
        out[col] = {**g, "14F": l14f}
    return out


def part9_line19(*, lines_7_to_16, line17, line18, reserved, reviewed):
    """lines_7_to_16: {"7","8","9","10a","10b","11","12","13","14a","14b","15","16"} column (c) amounts."""
    if reviewed is not True:
        raise refuse('K3 Parts 4 9 10', 'n/a', "K-3 Part IX requires an explicitly reviewed input set.", "K-3 Part IX requires an explicitly reviewed input set.")
    keys = ("7", "8", "9", "10a", "10b", "11", "12", "13", "14a", "14b", "15", "16")
    if set(lines_7_to_16) != set(keys):
        raise refuse('K3 Parts 4 9 10', '7', "K-3 Part IX needs lines 7, 8, 9, 10a, 10b, 11, 12, 13, 14a, 14b, 15 and 16.", "K-3 Part IX needs lines 7, 8, 9, 10a, 10b, 11, 12, 13, 14a, 14b, 15 and 16.")
    for line, v in reserved.items():
        if _amt(f"Part IX reserved line {line}", v) != ZERO:
            raise refuse('K3 Parts 4 9 10', 'see message', f"K-3 Part IX line {line} is reserved for future use; enter 0.", f"K-3 Part IX line {line} is reserved for future use; enter 0.")
    total = sum((_amt(f"Part IX line {k}", lines_7_to_16[k]) for k in keys), ZERO)
    l19 = total - (_amt("Part IX line 17", line17) + _amt("Part IX line 18", line18))
    if l19 < ZERO:
        raise refuse('K3 Parts 4 9 10', '19', "K-3 Part IX line 19 is below zero; lines 17 and 18 exceed lines 7-16.", "K-3 Part IX line 19 is below zero; lines 17 and 18 exceed lines 7-16.")
    return {"sum_7_to_16": total, "19": l19}


def _cols(label, table, lines, reserved_lines):
    out = {c: ZERO for c in P10_COLUMNS}
    for line in lines:
        row = table.get(line)
        if row is None or set(row) != set(P10_COLUMNS):
            raise refuse('K3 Parts 4 9 10', 'see message', f"K-3 Part X {label} line {line}: enter columns (a) through (g).", f"K-3 Part X {label} line {line}: enter columns (a) through (g).")
        for c in P10_COLUMNS:
            v = _amt(f"Part X {label} line {line} ({c})", row[c])
            if line in reserved_lines and v != ZERO:
                raise refuse('K3 Parts 4 9 10', 'see message', f"K-3 Part X {label} line {line} is reserved; enter 0.", f"K-3 Part X {label} line {line} is reserved; enter 0.")
            out[c] += v
    return out


def part10(*, gross_income, deductions, reviewed):
    """gross_income: {"1".."20": {col: amount}}; deductions: {"1".."23": {col: amount}}."""
    if reviewed is not True:
        raise refuse('K3 Parts 4 9 10', 'n/a', "K-3 Part X requires an explicitly reviewed input set.", "K-3 Part X requires an explicitly reviewed input set.")
    l21 = _cols("Section 1", gross_income, [str(i) for i in range(1, 21)], {"17", "18"})
    l24 = _cols("Section 2", deductions, [str(i) for i in range(1, 24)],
                {"19", "20", "21", "22", "23"})
    l25 = {c: l21[c] - l24[c] for c in P10_COLUMNS}
    return {"21": l21, "24": l24, "25": l25}
