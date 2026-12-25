"""Form 8606 (2025) Part III, Distributions From Roth IRAs: lines 19-25c.

Sources (pinned): f8606--2025 and i8606, data/irs-v1-sources-sha256.json. Parts I and II are in taxora/individual_retirement.py.
  line 21 = 19 - 20 (not below zero); line 22 = Roth contribution basis (zero ends the part when line 21 is zero);
  line 23 = 21 - 22 (not below zero; if more than zero the additional tax may apply, reported on Form 5329);
  line 24 = conversion and rollover basis; line 25a = 23 - 24 (not below zero); line 25b = qualified disaster distributions (Form 8915-F);
  line 25c = 25a - 25b less qualifying 2025 repayments treated as rollovers (not below zero), carried to Form 1040 line 4b.
Refused (ValueError): line 20 above $10,000 less prior first-time homebuyer distributions (entered limit); line 25b above line 25a;
repayments above the line 25a remainder; negative amounts; an unreviewed input.
Entered, not computed: lines 19, 20, 22, 24, 25b and the repayment reduction (from Forms 1099-R, prior-year 8606 and Form 8915-F).
Not built: the instructions' ordering worksheets for several Roth IRAs, the Form 5329 additional tax.

tax_year=2026: f8606--2026.pdf (sha256 eeb2c5a1..., data/irs-2026-pdf-sha256.json). Lines 1-18 (traditional_ira, 2026 only; 2025 is in individual_retirement) and lines 19-25c as printed on the 2026 form. The 2026 Instructions for Form 8606 are not pinned, so eligibility and the entered amounts stay with the reviewer.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
HOMEBUYER_LIFETIME = Decimal("10000.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8606', 'n/a', f"Form 8606 {label} cannot be negative.", f"Form 8606 {label} cannot be negative.")
    return m


def roth_distributions(*, line19, homebuyer_expenses, prior_homebuyer_distributions, roth_contribution_basis,
                       conversion_basis, qualified_disaster_25b="0", repayments_treated_as_rollovers="0", reviewed, tax_year=2025):
    if tax_year not in (2025, 2026):
        raise refuse('Form 8606', 'n/a', "Form 8606 is built for 2025 and 2026.", "Form 8606 is built for 2025 and 2026.")
    if reviewed is not True:
        raise refuse('Form 8606', 'n/a', "Form 8606 requires an explicitly reviewed input set.", "Form 8606 requires an explicitly reviewed input set.")
    l19, l20 = _a("line 19", line19), _a("line 20", homebuyer_expenses)
    if l20 > HOMEBUYER_LIFETIME - _a("prior homebuyer distributions", prior_homebuyer_distributions):
        raise refuse('Form 8606', '20', "Form 8606 line 20 can't exceed $10,000 less prior first-time homebuyer distributions.", "Form 8606 line 20 can't exceed $10,000 less prior first-time homebuyer distributions.")
    l21 = max(ZERO, l19 - l20)
    r = {"line19": l19, "line20": l20, "line21": l21}
    if l21 == 0:
        r.update(line23=ZERO, line25a=ZERO, line25b=ZERO, line25c=ZERO)
        return r
    l22 = _a("line 22", roth_contribution_basis)
    l23 = max(ZERO, l21 - l22)
    r.update(line22=l22, line23=l23)
    if l23 == 0:
        r.update(line25a=ZERO, line25b=ZERO, line25c=ZERO)
        return r
    l24 = _a("line 24", conversion_basis)
    l25a = max(ZERO, l23 - l24)
    l25b = _a("line 25b", qualified_disaster_25b)
    if l25b > l25a:
        raise refuse('Form 8606', '25b', "Form 8606 line 25b can't exceed line 25a.", "Form 8606 line 25b can't exceed line 25a.")
    rep = _a("repayments", repayments_treated_as_rollovers)
    if rep > l25a - l25b:
        raise refuse('Form 8606', '25a', "Form 8606 the repayment reduction can't exceed line 25a less line 25b.", "Form 8606 the repayment reduction can't exceed line 25a less line 25b.")
    r.update(line24=l24, line25a=l25a, line25b=l25b, line25c=l25a - l25b - rep, additional_tax_may_apply=l23 > 0)
    return r


def traditional_ira(*, nondeductible_contributions="0", prior_basis="0", late_contributions="0",
                    year_end_value="0", distributions="0", converted="0", qualified_disaster_15b="0",
                    repayments_treated_as_rollovers="0", reviewed, tax_year=2026):
    """2026 Form 8606 Parts I and II (lines 1-18). Lines 2, 4, 6, 7, 8, 15b and repayments are entered.

    The line 10 ratio is rounded half up to 5 places ("at least 3 places"), capped at 1.000.
    """
    if tax_year != 2026:
        raise refuse('Form 8606', 'n/a', "This Form 8606 Parts I and II path is 2026 only; 2025 uses the retirement workpaper.", "This Form 8606 Parts I and II path is 2026 only; 2025 uses the retirement workpaper.")
    if reviewed is not True:
        raise refuse('Form 8606', 'n/a', "Form 8606 requires an explicitly reviewed input set.", "Form 8606 requires an explicitly reviewed input set.")
    l1, l2, l4 = _a("line 1", nondeductible_contributions), _a("line 2", prior_basis), _a("line 4", late_contributions)
    l7, l8 = _a("line 7", distributions), _a("line 8", converted)
    if l4 > l1:
        raise refuse('Form 8606', '4', "Form 8606 line 4 can't be more than line 1.", "Form 8606 line 4 can't be more than line 1.")
    l3 = l1 + l2
    r = {"line1": l1, "line2": l2, "line3": l3}
    if l7 == 0 and l8 == 0:
        r.update(line14=l3)
        return r
    l5 = l3 - l4
    l6 = _a("line 6", year_end_value)
    l9 = l6 + l7 + l8
    l10 = min(Decimal("1.00000"), (l5 / l9).quantize(Decimal("0.00001"), rounding="ROUND_HALF_UP"))
    cent = Decimal("0.01")
    l11 = (l8 * l10).quantize(cent, rounding="ROUND_HALF_UP")
    l12 = (l7 * l10).quantize(cent, rounding="ROUND_HALF_UP")
    l13 = min(l11 + l12, l5)
    l11, l12 = min(l11, l13), l13 - min(l11, l13)
    l15a = l7 - l12
    l15b = _a("line 15b", qualified_disaster_15b)
    rep = _a("repayments", repayments_treated_as_rollovers)
    if l15b > l15a or rep > l15a - l15b:
        raise refuse('Form 8606', '15b', "Form 8606 line 15b and repayments can't exceed line 15a.", "Form 8606 line 15b and repayments can't exceed line 15a.")
    r.update(line4=l4, line5=l5, line6=l6, line7=l7, line8=l8, line9=l9, line10=l10, line11=l11, line12=l12,
             line13=l13, line14=l3 - l13, line15a=l15a, line15b=l15b, line15c=l15a - l15b - rep)
    if l8 > 0:
        r.update(line16=l8, line17=l11, line18=l8 - l11)
    r["form_1040_line_4b"] = r["line15c"] + r.get("line18", ZERO)
    return r


def conversion_only(*, converted, basis_in_converted="0", reviewed, tax_year=2026):
    """2026 Form 8606 Part II lines 16-18 for a filer who did not complete Part I (line 17 is entered)."""
    if tax_year != 2026:
        raise refuse('Form 8606', 'n/a', "This Form 8606 Part II path is 2026 only.", "This Form 8606 Part II path is 2026 only.")
    if reviewed is not True:
        raise refuse('Form 8606', 'n/a', "Form 8606 requires an explicitly reviewed input set.", "Form 8606 requires an explicitly reviewed input set.")
    l16, l17 = _a("line 16", converted), _a("line 17", basis_in_converted)
    if l17 > l16:
        raise refuse('Form 8606', '17', "Form 8606 line 17 can't be more than line 16.", "Form 8606 line 17 can't be more than line 16.")
    return {"line16": l16, "line17": l17, "line18": l16 - l17, "form_1040_line_4b": l16 - l17}
