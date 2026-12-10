"""Form 2441 (2025) line 5: spouse's earned income when the spouse was a full-time student or disabled.

Printed instructions (i2441--2025.pdf, Lines 4 and 5): for each month the spouse was a student or
disabled, the spouse is considered to have worked and earned at least $250 ($500 if the taxpayer had
two or more qualifying persons at any time in 2025). If the spouse also worked that month, the higher
of the floor or actual earnings is used. For other months, actual earnings are used.

Caller supplies the monthly flags (student or disabled) and monthly actual earnings for the spouse.
Student status requires enrollment as a full-time student for some part of 5 calendar months (caller
answers that); the flags here are the months in which the rule applies. Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money


class Form2441SpouseError(ValueError):
    pass


def spouse_earned_line5(*, monthly_flags, monthly_actual, two_or_more_qualifying_persons):
    """Return line 5 as a cent string. monthly_flags and monthly_actual are 12-item sequences."""
    if len(monthly_flags) != 12 or len(monthly_actual) != 12:
        raise Form2441SpouseError("Twelve monthly flags and twelve monthly earnings are required.")
    if any(type(f) is not bool for f in monthly_flags):
        raise Form2441SpouseError("Monthly student/disabled flags must be explicit booleans.")
    if type(two_or_more_qualifying_persons) is not bool:
        raise Form2441SpouseError("Qualifying-person count flag must be an explicit boolean.")
    try:
        actual = [money(x) for x in monthly_actual]
    except ValueError as exc:
        raise Form2441SpouseError(f"Monthly earnings: {exc}") from None
    if any(x < 0 for x in actual):
        raise Form2441SpouseError("Monthly earnings cannot be negative.")
    floor = Decimal("500") if two_or_more_qualifying_persons else Decimal("250")
    total = Decimal("0")
    for flagged, earned in zip(monthly_flags, actual):
        total += max(floor, earned) if flagged else earned
    return f"{total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"
