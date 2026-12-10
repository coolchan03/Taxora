"""Form 8962 (2025), rough draft: Premium Tax Credit reconciliation, Part I annual lines 1-7 and Part II
annual totals (lines 24-29) only. Monthly lines 12-23 and alternative entries (lines 30-36) are caller-supplied
totals.

Printed captions checked against f8962--2025.pdf. Defaults: caller supplies line 1 (tax family size), line
2a (MAGI), line 2b (other household MAGI), line 4 (federal poverty line from Table 1-1..1-3), line 7 (applicable
figure as a decimal percentage from the instructions table), line 24 total PTC, line 25 advance payments,
line 28 repayment limitation. Line 5 = line 3 divided by line 4, times 100, rounded to a whole percent (default).
Line 8a = line 3 x line 7 (annual contribution); line 8b = 8a / 12.
Line 26 = max(0, 24 - 25); line 27 = max(0, 25 - 24); line 29 = min(27, 28).
Refused: line 7 missing; policy monthly data not checked here.
Rough draft; no OpenTaxSolver routine for Form 8962 in the 2025 package.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money


class Form8962Error(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form8962Error(f"Form 8962 {label}: {exc}") from None
    if v < 0:
        raise Form8962Error(f"Form 8962 {label} cannot be negative.")
    return v


def premium_tax_credit(*, line1_family_size, line2a_magi, line2b_other_magi="0.00", line4_fpl,
                       line7_applicable_pct, line24_total_ptc, line25_advance, line28_repayment_limit):
    if type(line1_family_size) is not int or line1_family_size < 1:
        raise Form8962Error("Tax family size must be a whole number of at least 1.")
    l2a = _amt(line2a_magi, "line 2a")
    l2b = _amt(line2b_other_magi, "line 2b")
    l3 = l2a + l2b
    l4 = _amt(line4_fpl, "line 4")
    if l4 == 0:
        raise Form8962Error("Federal poverty line must be greater than zero.")
    l5 = (l3 / l4 * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    l7 = Decimal(str(line7_applicable_pct))
    if not (Decimal("0") <= l7 <= Decimal("1")):
        raise Form8962Error("Applicable figure must be a fraction from 0 to 1 (for example 0.0850).")
    l8a = (l3 * l7).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l8b = (l8a / Decimal("12")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    l24 = _amt(line24_total_ptc, "line 24")
    l25 = _amt(line25_advance, "line 25")
    l26 = max(Decimal("0"), l24 - l25)
    l27 = max(Decimal("0"), l25 - l24)
    l28 = _amt(line28_repayment_limit, "line 28")
    l29 = min(l27, l28)
    f = lambda d: f"{d:.2f}"
    return {"3": f(l3), "5": f"{l5:.0f}", "8a": f(l8a), "8b": f(l8b), "24": f(l24), "25": f(l25),
            "26": f(l26), "27": f(l27), "28": f(l28), "29": f(l29),
            "schedule3_line9": f(l26), "schedule2_line1a": f(l29),
            "schema": "taxora/form8962-draft/2025", "rough_draft": True, "can_file": False}
