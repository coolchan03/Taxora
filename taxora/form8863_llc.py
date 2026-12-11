"""Form 8863 (2025) Lifetime Learning Credit, Part II lines 10-19 only.

Printed lines (f8863--2025.pdf, page 2):
  10. Total of Part III line 31 (adjusted qualified education expenses) for all students (caller).
  11. Smaller of line 10 or $10,000.      12. Line 11 times 20%.
  13. $180,000 MFJ, otherwise $90,000.   14. Form 1040 line 11b (modified AGI, caller).
  15. Line 13 minus line 14; if zero or less, line 18 is 0.
  16. $20,000 MFJ, otherwise $10,000.
  17. Line 15 / line 16 (rounded to three places); 1.000 when line 15 is at least line 16.
  18. Line 12 times line 17.
  19. Nonrefundable education credit: Credit Limit Worksheet line 7 (taxora/form8863_credit_limit.py).

Refused, not built: married filing separately, any American opportunity credit on the same return
(its nonrefundable line 9 would need the combined Credit Limit Worksheet), and a Part III line 31
that is not supplied as an exact amount. Review-only; the caller owns eligibility answers.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.form8863_credit_limit import credit_limit

ZERO = Decimal("0")


class Form8863LLCError(ValueError):
    pass


def _amount(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form8863LLCError(f"Form 8863 {label}: {exc}") from None
    if v < 0:
        raise Form8863LLCError(f"Form 8863 {label} cannot be negative.")
    return v


def lifetime_learning(*, filing_status, magi, expenses, form1040_line18, schedule3_1,
                      schedule3_2, schedule3_6d, schedule3_6l, american_opportunity_line9="0.00"):
    """Return Form 8863 Part II lines 10-19 as strings (lines 10-16 cents, 17 three places)."""
    if filing_status not in ("single", "hoh", "qss", "mfj"):
        raise Form8863LLCError("Unsupported filing status for the lifetime learning credit.")
    if _amount(american_opportunity_line9, "line 9 (American opportunity)") != 0:
        raise Form8863LLCError("Combined American opportunity and lifetime learning credit is not built.")

    fmt = lambda d: f"{d:.2f}"
    line10 = _amount(expenses, "line 10 adjusted qualified education expenses")
    m = _amount(magi, "line 14 modified AGI")

    line11 = min(line10, Decimal("10000"))
    line12 = (line11 * Decimal("0.20")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    line13 = Decimal("180000") if filing_status == "mfj" else Decimal("90000")
    line14 = m
    line15 = max(ZERO, line13 - line14)
    line16 = Decimal("20000") if filing_status == "mfj" else Decimal("10000")
    if line15 == 0:
        line17 = ZERO
        line18 = ZERO
    else:
        ratio = Decimal("1") if line15 >= line16 else (line15 / line16)
        line17 = ratio.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        line18 = (line12 * line17).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    # Form 8863 line 19 = Credit Limit Worksheet line 7 (i8863--2025.pdf p.8): line 1 is line 18 here.
    wk = credit_limit(line18_lifetime=fmt(line18), line9_american="0.00", form1040_line18=form1040_line18,
                      schedule3_1=schedule3_1, schedule3_2=schedule3_2, schedule3_6d=schedule3_6d,
                      schedule3_6l=schedule3_6l)
    line19 = money(wk["7"])

    return {"10": fmt(line10), "11": fmt(line11), "12": fmt(line12), "13": fmt(line13),
            "14": fmt(line14), "15": fmt(line15), "16": fmt(line16), "17": f"{line17:.3f}",
            "18": fmt(line18), "19": fmt(line19)}
