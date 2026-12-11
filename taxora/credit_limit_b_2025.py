"""Schedule 8812 Credit Limit Worksheet B, 2025 (item 31 draft). Review-only.

Source: references/federal/irs/2025/i1040s8--2025.pdf, "Credit Limit Worksheet B" (lines 1-15) and
"Credit Limit Worksheet B-Continued" (lines 10-14). Line 15 (Schedule 3 lines 5a, 6c, 6g, 6h) is the
amount entered on Credit Limit Worksheet A line 4.

Explicit inputs (not computed here): Schedule 8812 line 12; the number of qualifying children under 17
with an SSN; Earned Income Worksheet line 7; Additional Medicare / RRTA worksheet amounts or the
withholding totals on lines 7-8; Form 1040 line 27a plus Schedule 3 line 11 (line 10); and the four
Schedule 3 credit lines (line 15). Conditions 1-3 for using the worksheet are the caller's responsibility.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money


class CreditLimitBError(ValueError):
    pass


CENT = Decimal("0.01")


def _nonneg(name, v):
    if v < 0:
        raise CreditLimitBError(f"{name} cannot be negative.")
    return v


def credit_limit_b(*, line1_sch8812_line12, children_under17, earned_income, bona_fide_pr=False,
                   line7_withholding="0.00", line8_schedule_amounts="0.00", line10_form1040_plus_sch3="0.00",
                   line15_sch3_credits="0.00") -> dict:
    """Return Worksheet B line 14 (remaining limit before the other credits) and line 15 (other credits).

    Line 2 = children x $1,700. Lines 4-5 use earned income above $2,500 at 15%. Lines 7-11 apply only when
    line 2 is at least $5,100 and line 5 is below line 1 (or, for a bona fide Puerto Rico resident, when
    line 5 is below line 1 and line 2 is at least $5,100). Line 13 = smaller of line 2 or line 12.
    """
    l1 = _nonneg("Schedule 8812 line 12", money(line1_sch8812_line12))
    if not isinstance(children_under17, int) or children_under17 < 0:
        raise CreditLimitBError("children_under17 must be a nonnegative integer.")
    l2 = Decimal(children_under17) * Decimal("1700")
    l3 = _nonneg("earned income", money(earned_income))
    l4 = max(Decimal("0"), l3 - Decimal("2500"))
    l5 = (l4 * Decimal("0.15")).quantize(CENT, rounding=ROUND_HALF_UP)
    if l2 >= Decimal("5100"):
        if l5 >= l1:
            l11 = Decimal("0")
            l12 = l5
        else:
            l7 = _nonneg("line 7 withholding", money(line7_withholding))
            l8 = _nonneg("line 8 amounts", money(line8_schedule_amounts))
            l9 = l7 + l8
            l10 = _nonneg("line 10", money(line10_form1040_plus_sch3))
            l11 = max(Decimal("0"), l9 - l10)
            l12 = max(l5, l11)
    else:
        l11 = Decimal("0")
        l12 = l5
    l13 = min(l2, l12)
    l14 = Decimal("0") if l13 > l1 else l1 - l13
    l15 = _nonneg("line 15 Schedule 3 credits", money(line15_sch3_credits))
    return {"line2": f"{l2:.2f}", "line5": f"{l5:.2f}", "line11": f"{l11:.2f}", "line12": f"{l12:.2f}",
            "line13": f"{l13:.2f}", "line14": f"{l14:.2f}", "line15": f"{l15:.2f}"}
