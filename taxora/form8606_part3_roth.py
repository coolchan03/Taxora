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
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
HOMEBUYER_LIFETIME = Decimal("10000.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 8606 {label} cannot be negative.")
    return m


def roth_distributions(*, line19, homebuyer_expenses, prior_homebuyer_distributions, roth_contribution_basis,
                       conversion_basis, qualified_disaster_25b="0", repayments_treated_as_rollovers="0", reviewed):
    if reviewed is not True:
        raise ValueError("Form 8606 requires an explicitly reviewed input set.")
    l19, l20 = _a("line 19", line19), _a("line 20", homebuyer_expenses)
    if l20 > HOMEBUYER_LIFETIME - _a("prior homebuyer distributions", prior_homebuyer_distributions):
        raise ValueError("Form 8606 line 20 can't exceed $10,000 less prior first-time homebuyer distributions.")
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
        raise ValueError("Form 8606 line 25b can't exceed line 25a.")
    rep = _a("repayments", repayments_treated_as_rollovers)
    if rep > l25a - l25b:
        raise ValueError("Form 8606 the repayment reduction can't exceed line 25a less line 25b.")
    r.update(line24=l24, line25a=l25a, line25b=l25b, line25c=l25a - l25b - rep, additional_tax_may_apply=l23 > 0)
    return r
