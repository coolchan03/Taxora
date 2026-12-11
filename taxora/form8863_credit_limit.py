"""Form 8863 Credit Limit Worksheet (2025), which computes Form 8863 line 19.

Source: references/federal/irs/2025/i8863--2025.pdf, page 8, "Credit Limit Worksheet":
  1. Form 8863 line 18 (lifetime learning credit)           -> line 1
  2. Form 8863 line 9 (American opportunity nonrefundable)  -> line 2
  3. Add lines 1 and 2
  4. Form 1040 line 18 (add lines 16 and 17)
  5. Total of Schedule 3 (Form 1040) lines 1, 2, 6d and 6l
  6. Subtract line 5 from line 4
  7. Smaller of line 3 or line 6 -> Form 8863 line 19

Each input is required and explicit (never defaulted). Negative inputs are refused. A negative line 6
(Schedule 3 credits above line 4) leaves no room for the education credit, so line 7 is reported as
zero; the printed worksheet does not say what to enter in that case, so this is an interpretation.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0")


class CreditLimitError(ValueError):
    pass


def _amount(raw, label):
    if raw is None:
        raise CreditLimitError(f"Credit Limit Worksheet {label} is required; enter zero explicitly.")
    try:
        v = money(raw)
    except ValueError as exc:
        raise CreditLimitError(f"Credit Limit Worksheet {label}: {exc}") from None
    if v < 0:
        raise CreditLimitError(f"Credit Limit Worksheet {label} cannot be negative.")
    return v


def credit_limit(*, line18_lifetime, line9_american, form1040_line18, schedule3_1,
                 schedule3_2, schedule3_6d, schedule3_6l) -> dict:
    """Return Credit Limit Worksheet lines 1-7 as cent strings; line 7 is Form 8863 line 19."""
    l1 = _amount(line18_lifetime, "line 1 (Form 8863 line 18)")
    l2 = _amount(line9_american, "line 2 (Form 8863 line 9)")
    l3 = l1 + l2
    l4 = _amount(form1040_line18, "line 4 (Form 1040 line 18)")
    l5 = (_amount(schedule3_1, "Schedule 3 line 1") + _amount(schedule3_2, "Schedule 3 line 2")
          + _amount(schedule3_6d, "Schedule 3 line 6d") + _amount(schedule3_6l, "Schedule 3 line 6l"))
    l6 = l4 - l5
    l7 = max(ZERO, min(l3, l6))
    f = lambda d: f"{d:.2f}"
    return {"1": f(l1), "2": f(l2), "3": f(l3), "4": f(l4), "5": f(l5), "6": f(l6), "7": f(l7)}
