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


def _refused(line, message, fix):
    raise DiagnosticError(make("blocker", FORM, line, message, fix))


def _amount(value, line):
    try:
        return money(str(value) if isinstance(value, Decimal) else value)
    except (TypeError, ValueError):
        _refused(line, f"{FORM} {line} is not a valid amount.",
                 "Enter a finite amount with no more than two decimal places.")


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
