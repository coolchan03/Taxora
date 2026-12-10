"""2025 Schedule 8812 Credit Limit Worksheet A (Form 1040 instructions for Schedule 8812).

Printed lines (i1040s8--2025.pdf, Credit Limit Worksheet A):
  1. Form 1040 line 18 tax.
  2. Sum of Schedule 3 lines 1, 2, 3, 4, 5b, 6d, 6f, 6l and 6m (caller supplies each amount).
  3. Line 1 minus line 2.
  4. Credit Limit Worksheet B amount, or 0 when Worksheet B is not completed.
  5. Line 3 minus line 4; enter on Schedule 8812 line 13.

Worksheet B is required only when Schedule 8812 line 4 (qualifying children under 17 with an SSN)
is more than zero AND the return claims mortgage interest credit (8396), adoption credit (8839),
residential clean energy credit (5695 Part I) or the DC first-time homebuyer credit (8859).
Worksheet B is not built: that combination is refused. A negative line 3 or line 5 is refused
for review rather than floored, because the printed form does not define that case.
"""
from decimal import Decimal

from taxora.money import money

SCHEDULE3_LINES = ("1", "2", "3", "4", "5b", "6d", "6f", "6l", "6m")
WORKSHEET_B_CREDITS = ("8396", "8839", "5695_part_1", "8859")


class Schedule8812WorksheetAError(ValueError):
    pass


def _amount(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Schedule8812WorksheetAError(f"Credit Limit Worksheet A {label}: {exc}") from None
    return v


def _fmt(d):
    return f"{d:.2f}"


def credit_limit_worksheet_a(*, line18_tax, schedule3=None, schedule8812_line4_count=0,
                             worksheet_b_credits_claimed=()):
    """Return Credit Limit Worksheet A lines 1-5 as cent strings.

    schedule3: mapping of Schedule 3 line key (e.g. "1", "6d") to a cent string. Missing keys are 0.
    schedule8812_line4_count: qualifying children under 17 with SSN (Schedule 8812 line 4).
    worksheet_b_credits_claimed: subset of WORKSHEET_B_CREDITS the return claims.
    """
    schedule3 = dict(schedule3 or {})
    unknown = set(schedule3) - set(SCHEDULE3_LINES)
    if unknown:
        raise Schedule8812WorksheetAError(f"Unsupported Schedule 3 line(s): {sorted(unknown)}.")
    if type(schedule8812_line4_count) is not int or schedule8812_line4_count < 0:
        raise Schedule8812WorksheetAError("Schedule 8812 line 4 must be a nonnegative whole number.")
    claimed = set(worksheet_b_credits_claimed)
    if claimed - set(WORKSHEET_B_CREDITS):
        raise Schedule8812WorksheetAError("Unsupported credit named for Worksheet B review.")

    line1 = _amount(line18_tax, "line 1")
    line2 = sum((_amount(schedule3.get(k, "0"), f"Schedule 3 line {k}") for k in SCHEDULE3_LINES),
                Decimal("0"))
    line3 = line1 - line2
    if line3 < 0:
        raise Schedule8812WorksheetAError("Credit Limit Worksheet A line 3 is negative: refer for review.")

    if schedule8812_line4_count > 0 and claimed:
        raise Schedule8812WorksheetAError(
            "Credit Limit Worksheet B required (line 4 above zero with 8396, 8839, 5695 Part I or 8859): not built.")

    line4 = Decimal("0")
    line5 = line3 - line4
    return {"1": _fmt(line1), "2": _fmt(line2), "3": _fmt(line3), "4": _fmt(line4), "5": _fmt(line5)}
