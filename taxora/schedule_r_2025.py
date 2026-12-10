"""Schedule R (Form 1040) 2025, rough draft: credit for the elderly or the disabled, lines 12-22.

Printed captions checked against f1040sr--2025.pdf (lines 10-22). Caller supplies the Part I
checkbox answers as the line 12 amount (line 10 or 11 base, smaller of), the nontaxable pension or
disability income (line 13c), Form 1040 line 11 AGI (line 14), and the line 21 tax limit from the
Credit Limit Worksheet in the instructions (not built; caller supplies and it is labelled as such).
Line 15 base amount is computed from filing status (5,000 single/HOH/QSS; 7,500 MFJ with one spouse
qualifying; 10,000 MFJ with both; 5,000 MFS living apart). Line 16 = line 14 minus line 15 (not below
zero); line 17 = half of line 16; line 18 = 13c + 17; line 19 = line 12 minus line 18 (not below
zero, credit stops at zero); line 20 = 15% of line 19; line 22 = smaller of line 20 or line 21.
Rough draft: no OpenTaxSolver routine for Schedule R in the 2025 package.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money


class ScheduleRError(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise ScheduleRError(f"Schedule R {label}: {exc}") from None
    if v < 0:
        raise ScheduleRError(f"Schedule R {label} cannot be negative.")
    return v


def credit_elderly(*, filing_status, line12_base, line13c="0.00", line14_agi, line21_tax_limit,
                   mfj_both_qualify=False):
    if filing_status not in ("single", "hoh", "qss", "mfj", "mfs"):
        raise ScheduleRError("Unsupported filing status for Schedule R.")
    if filing_status == "mfj":
        base = Decimal("10000") if mfj_both_qualify else Decimal("7500")
    elif filing_status == "mfs":
        base = Decimal("5000")
    else:
        base = Decimal("5000")
    l12 = _amt(line12_base, "line 12")
    l13c = _amt(line13c, "line 13c")
    l14 = _amt(line14_agi, "line 14 AGI")
    l15 = base
    l16 = max(Decimal("0"), l14 - l15)
    l17 = (l16 / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l18 = l13c + l17
    l19 = max(Decimal("0"), l12 - l18)
    l20 = (l19 * Decimal("0.15")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l21 = _amt(line21_tax_limit, "line 21 (Credit Limit Worksheet, caller supplied)")
    l22 = min(l20, l21)
    f = lambda d: f"{d:.2f}"
    return {"12": f(l12), "13c": f(l13c), "14": f(l14), "15": f(l15), "16": f(l16), "17": f(l17),
            "18": f(l18), "19": f(l19), "20": f(l20), "21": f(l21), "22": f(l22),
            "form1040_line17_credit": f(l22), "schema": "taxora/schedule-r-draft/2025",
            "rough_draft": True, "can_file": False}
