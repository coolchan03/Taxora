"""Schedule H (Form 1040) 2025, rough draft: household employment taxes, Section A lines 1-8 and
the simple-FUTA path (line 16, Section B skipped) with lines 25 and 26.

Printed captions checked against f1040sh--2025.pdf. Rates: social security 12.4% (line 2), Medicare
2.9% (line 4), Additional Medicare 0.9% (line 6), FUTA 0.6% (line 16). Line 8 = lines 2, 4, 6 and 7.
Line 25 = line 8 unless Schedule H line C is "Yes" (then zero). Line 26 = line 16 (or line 24) plus line 25.

Defaults chosen (rough draft):
- Caller supplies line 1, 3, 5 and 15 already capped to the per-employee wage bases; no cap applied here.
- Line 9 must be "No" for this draft; a "Yes" means the Form 1040 Schedule H household-threshold path and
  Section B (credit reduction states, lines 17-24) are needed, which are refused.
- Line 16 is used only when no credit-reduction state applies (line 10 answered and state FUTA 0 or
  line 11 "Yes"); the caller asserts this with a boolean. Section B is refused.
Rough draft; no OpenTaxSolver routine for Schedule H in the 2025 package.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money


class ScheduleHError(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise ScheduleHError(f"Schedule H {label}: {exc}") from None
    if v < 0:
        raise ScheduleHError(f"Schedule H {label} cannot be negative.")
    return v


def _r(x, rate):
    return (x * Decimal(rate)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def household_employment(*, line1_ss_wages, line3_medicare_wages, line5_addl_medicare_wages="0.00",
                         line7_withheld="0.00", line9_threshold_yes=False, simple_futa_only=True,
                         line15_futa_wages="0.00", line_c_yes_no_tax_on_line8=False,
                         section_b_needed=False):
    if line9_threshold_yes:
        raise ScheduleHError("Line 9 Yes (household threshold) requires the full Schedule H path: not built.")
    if section_b_needed or not simple_futa_only:
        raise ScheduleHError("Section B (credit reduction, lines 17-24) not built.")
    l1 = _amt(line1_ss_wages, "line 1")
    l2 = _r(l1, "0.124")
    l3 = _amt(line3_medicare_wages, "line 3")
    l4 = _r(l3, "0.029")
    l5 = _amt(line5_addl_medicare_wages, "line 5")
    l6 = _r(l5, "0.009")
    l7 = _amt(line7_withheld, "line 7")
    l8 = l2 + l4 + l6 + l7
    l15 = _amt(line15_futa_wages, "line 15")
    l16 = _r(l15, "0.006")
    l25 = Decimal("0") if line_c_yes_no_tax_on_line8 else l8
    l26 = l16 + l25
    f = lambda d: f"{d:.2f}"
    return {"1": f(l1), "2": f(l2), "3": f(l3), "4": f(l4), "5": f(l5), "6": f(l6), "7": f(l7),
            "8": f(l8), "15": f(l15), "16": f(l16), "25": f(l25), "26": f(l26),
            "schema": "taxora/schedule-h-draft/2025", "rough_draft": True, "can_file": False}
