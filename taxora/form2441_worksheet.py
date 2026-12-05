"""Form 2441 (2025) Credit Limit Worksheet, the amount for line 10.

From the 2025 instructions (i2441--2025.pdf, "Line 10 Credit Limit Worksheet"):
  1. Form 1040 line 18.
  2. Schedule 3 (Form 1040) line 1 (foreign tax credit) plus Form 8978 line 14.
  3. Subtract line 2 from line 1. This is line 10. If zero or less, stop: no credit.
Review-only. Callers supply the Form 1040 line 18 figure (the chain's line "18").
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0")


class Form2441WorksheetError(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form2441WorksheetError(f"Form 2441 Credit Limit Worksheet {label}: {exc}") from None
    if v < 0:
        raise Form2441WorksheetError(f"Form 2441 Credit Limit Worksheet {label} cannot be negative.")
    return v


def credit_limit(*, form1040_line18, schedule3_line1="0", form8978_line14="0"):
    """Return the worksheet lines as cent strings, with line 10 and whether any credit is allowed.

    Line 10 is the worksheet line 3 result. When it is zero or less, the credit is refused and the
    result has allowed False and line 10 "0.00".
    """
    l1 = _amt(form1040_line18, "line 1 (Form 1040 line 18)")
    l2 = _amt(schedule3_line1, "line 2 (Schedule 3 line 1)") + _amt(form8978_line14, "line 2 (Form 8978 line 14)")
    l3 = l1 - l2
    allowed = l3 > 0
    line10 = l3 if allowed else ZERO
    q = lambda v: format(v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f")
    return {"1": q(l1), "2": q(l2), "3": q(l3), "10": q(line10), "allowed": allowed}
