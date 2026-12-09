"""Schedule M-3 (Form 1120) Part I line 11 and Part II line 30 ties.

Printed notes: Part I line 11 = lines 4 through 10 combined (signed as printed; negative
entries are reductions). Part I line 11 must equal Part II line 30(a). Part II line 30(d)
must equal Form 1120 page 1 line 28. Exact Decimal money. Blank input is refused.
"""
from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money

FORM = "Schedule M-3"
PART1_LINES = ("4", "5", "6", "7a", "7b", "7c", "8", "9", "10a")
PART2_COLUMNS = ("a", "b", "c", "d")
PART2_INCOME_LINES = tuple(str(line) for line in range(1, 26))
PART3_EXPENSE_LINES = tuple(str(line) for line in range(1, 39))


def _refused(line, message, fix):
    raise DiagnosticError(make("blocker", FORM, line, message, fix))


def _amount(value, line):
    try:
        return money(str(value) if isinstance(value, Decimal) else value)
    except (TypeError, ValueError):
        _refused(line, f"{FORM} {line} is not a valid amount.",
                 "Enter a finite amount with no more than two decimal places.")


def _columns(values, line):
    if not isinstance(values, dict) or set(values) != set(PART2_COLUMNS):
        _refused(line, f"{FORM} {line} requires all four reviewed columns (a) through (d).",
                 "Provide financial statement, temporary difference, permanent difference, and taxable amounts; enter zero explicitly where applicable.")
    return {column: _amount(values[column], f"{line} column ({column})")
            for column in PART2_COLUMNS}


def calculate_part2_income_total(lines):
    """Calculate Schedule M-3 Part II line 26 from reviewed lines 1-25."""
    if not isinstance(lines, dict) or set(lines) != set(PART2_INCOME_LINES):
        missing = (sorted(set(PART2_INCOME_LINES) - set(lines), key=int)
                   if isinstance(lines, dict) else [])
        target = f"Part II line {missing[0]}" if missing else "Part II lines 1-25"
        _refused(target, "Schedule M-3 Part II requires every reviewed income/loss line from 1 through 25.",
                 "Provide all four signed columns for lines 1-25, entering zero in unused lines.")
    totals = {column: money("0.00") for column in PART2_COLUMNS}
    for line_number in PART2_INCOME_LINES:
        values = _columns(lines[line_number], f"Part II line {line_number}")
        for column in PART2_COLUMNS:
            totals[column] += values[column]
    return totals


def calculate_part3_expense_total(lines):
    """Calculate Schedule M-3 Part III line 39 from reviewed lines 1-38."""
    if not isinstance(lines, dict) or set(lines) != set(PART3_EXPENSE_LINES):
        missing = (sorted(set(PART3_EXPENSE_LINES) - set(lines), key=int)
                   if isinstance(lines, dict) else [])
        target = f"Part III line {missing[0]}" if missing else "Part III lines 1-38"
        _refused(target, "Schedule M-3 Part III requires every reviewed expense/deduction line from 1 through 38.",
                 "Provide all four signed columns for lines 1-38, entering zero in unused lines.")
    totals = {column: money("0.00") for column in PART2_COLUMNS}
    for line_number in PART3_EXPENSE_LINES:
        values = _columns(lines[line_number], f"Part III line {line_number}")
        for column in PART2_COLUMNS:
            totals[column] += values[column]
    return totals


def calculate_part2_summary(*, line26, line27, line28, part1_line11,
                            page1_line28):
    """Calculate non-mixed Form 1120 Schedule M-3 Part II lines 29a and 30.

    Lines 26-28 are reviewed four-column subtotals. For a non-mixed filer,
    line 29a is their column-wise sum and line 30 carries those reconciliation
    totals. Line 28 contains only no-difference items, so columns (b) and (c)
    must be zero and columns (a) and (d) must agree.
    """
    line26_values = _columns(line26, "Part II line 26")
    line27_values = _columns(line27, "Part II line 27")
    line28_values = _columns(line28, "Part II line 28")
    if (line28_values["b"] != 0 or line28_values["c"] != 0
            or line28_values["a"] != line28_values["d"]):
        _refused("Part II line 28", "No-difference items must have equal columns (a) and (d), with zero temporary and permanent differences.",
                 "Move any item with a book-tax difference to its applicable Schedule M-3 line and reconcile line 28 columns (a) and (d).")
    line29a = {
        column: line26_values[column] + line27_values[column] + line28_values[column]
        for column in PART2_COLUMNS
    }
    line30a = _amount(part1_line11, "Part I line 11")
    line30d = _amount(page1_line28, "Form 1120 page 1 line 28")
    if line29a["a"] != line30a:
        _refused("Part I 11 / Part II 30(a)",
                 f"Calculated Part II line 30(a) {line29a['a']} does not equal Part I line 11 {line30a}.",
                 "Correct reviewed Part II line 26-28 subtotals or Part I line 11 so the book-income reconciliation agrees.")
    if line29a["d"] != line30d:
        _refused("Part II 30(d) / Form 1120 page 1 line 28",
                 f"Calculated Part II line 30(d) {line29a['d']} does not equal Form 1120 page 1 line 28 {line30d}.",
                 "Correct reviewed Part II line 26-28 subtotals or Form 1120 page 1 line 28 so taxable income agrees.")
    return {"line26": line26_values, "line27": line27_values,
            "line29a": line29a,
            "line30": dict(line29a)}


def part1_line11(lines: dict) -> Decimal:
    total = Decimal("0.00")
    for key in PART1_LINES:
        value = lines.get(key)
        if value is None:
            _refused(f"Part I {key}", f"Missing M-3 Part I line {key}; enter 0 if none.", "Enter the reviewed Part I amount, using 0.00 when the printed line is none.")
        try:
            total += money(value)
        except (TypeError, ValueError):
            _refused(f"Part I {key}", f"M-3 Part I line {key} is not a valid amount.", "Enter a finite amount with no more than two decimal places.")
    return total


def tie_part1_line11_to_part2_line30a(line11: Decimal, part2_line30a) -> list:
    part2 = _amount(part2_line30a, "Part II 30(a)")
    line11 = _amount(line11, "Part I 11")
    if line11 == part2:
        return []
    return [make(
        "blocker", FORM, "Part I 11 / Part II 30(a)",
        f"Part I line 11 {line11} does not equal Part II line 30(a) {part2}.",
        "Correct the Part I reconciling lines or Part II line 30(a) so both match.",
    )]


def tie_part2_line30d_to_page1_line28(part2_line30d, page1_line28) -> list:
    d = _amount(part2_line30d, "Part II 30(d)")
    page1 = _amount(page1_line28, "Form 1120 page 1 line 28")
    if d == page1:
        return []
    return [make(
        "blocker", FORM, "Part II 30(d) / Form 1120 page 1 line 28",
        f"Part II line 30(d) {d} does not equal Form 1120 page 1 line 28 {page1}.",
        "Correct the Part II reconciliation so column (d) equals page 1 line 28.",
    )]
