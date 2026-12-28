"""Section 1446 adjusted seasonal amount for one foreign partner and one installment.

Sources (read 2026-12-17): 26 CFR 1.1446-3(b)(1) (Cornell LII, law.cornell.edu/cfr/text/26/1.1446-3): the installment
of 1446 tax due for a foreign partner "equals the excess of the section 6655(e)(2)(B)(ii) percentage of the annualized
1446 tax for that partner (or, if applicable, the adjusted seasonal amount) for the relevant installment period, over
the aggregate amount of 1446 tax installment payments previously paid with respect to that partner"; and 26 U.S.C.
6655(e)(3) (Cornell LII, law.cornell.edu/uscode/text/26/6655):
  (B) applies only if the base period percentage for any 6 consecutive months of the taxable year is at least 70%;
  (C) the amount is: (i) take the taxable income for all months during the taxable year preceding the filing month,
      (ii) divide it by the base period percentage for all months preceding the filing month, (iii) determine the tax on
      that amount, (iv) multiply the tax by the base period percentage for the filing month and all months preceding it;
  (A) the adjusted seasonal installment is the excess of 100 percent of that amount over all prior required
      installments; (D) the "filing month" is the month the installment is required to be paid.
Section 1446 tax is linear in each kind of ECTI (a flat rate per kind), so step (iii) is applied kind by kind and added.
Rates (percent) are those of taxora.form1446_installments: 21 for a corporate partner, otherwise 37, 28, 25 and 20 for
ordinary, 28%-rate gain, unrecaptured section 1250 gain and adjusted net capital gain.
Entered, not computed: the base period percentages (the pinned statute text leaves open how the three-year average is
pooled, so the caller supplies the percentages used), the partner's ECTI by kind for the months before the filing
month, and prior installments paid for the partner.
Refused (ValueError): a base period percentage not above zero and at most 1; "through the filing month" below
"preceding months"; a six-month base period percentage below 70% (the method doesn't apply); a negative amount or an
unknown kind; an unreviewed input set.
Not built: deriving the base period percentages from the three preceding years' monthly income, the choice between this
amount and the annualized amount (the lesser governs under 6655(e)(1)(A)), and the addition to tax.
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.form1446_installments import KINDS, NONCORPORATE
from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
SEVENTY = Decimal("0.70")


def _pct(label, v):
    if not isinstance(v, str):
        raise refuse('Form 1446', 'n/a', f"1446 seasonal {label} must be an exact decimal string.", f"1446 seasonal {label} must be an exact decimal string.")
    d = Decimal(v)
    if d <= 0 or d > 1:
        raise refuse('Form 1446', 'n/a', f"1446 seasonal {label} must be above 0 and at most 1.", f"1446 seasonal {label} must be above 0 and at most 1.")
    return d


def adjusted_seasonal_amount(*, corporate_partner, ecti_before_filing_month, base_pct_before, base_pct_through,
                             max_six_month_base_pct, prior_installments_paid, reviewed):
    """ecti_before_filing_month: {kind: amount} for the months preceding the filing month. Returns the amount under
    6655(e)(3)(C) and the adjusted seasonal installment."""
    if reviewed is not True:
        raise refuse('Form 1446', 'n/a', "1446 adjusted seasonal amount requires an explicitly reviewed input set.", "1446 adjusted seasonal amount requires an explicitly reviewed input set.")
    if not isinstance(corporate_partner, bool):
        raise refuse('Form 1446', 'n/a', "1446 seasonal needs an explicit corporate_partner Yes/No.", "1446 seasonal needs an explicit corporate_partner Yes/No.")
    before, through = _pct("base period percentage before the filing month", base_pct_before), \
        _pct("base period percentage through the filing month", base_pct_through)
    if through < before:
        raise refuse('Form 1446', 'n/a', "1446 seasonal: the percentage through the filing month cannot be below the percentage for "
                         "the months before it.", "1446 seasonal: the percentage through the filing month cannot be below the percentage for "
                         "the months before it.")
    if _pct("six-month base period percentage", max_six_month_base_pct) < SEVENTY:
        raise refuse('Form 1446', 'n/a', "1446 seasonal: the adjusted seasonal method applies only if the base period percentage for "
                         "some 6 consecutive months is at least 70%.", "1446 seasonal: the adjusted seasonal method applies only if the base period percentage for "
                         "some 6 consecutive months is at least 70%.")
    prior = money(prior_installments_paid if isinstance(prior_installments_paid, str)
                  else str(prior_installments_paid))
    if prior < 0:
        raise refuse('Form 1446', 'n/a', "1446 seasonal prior installments cannot be negative.", "1446 seasonal prior installments cannot be negative.")
    if set(ecti_before_filing_month) - set(KINDS):
        raise refuse('Form 1446', 'n/a', "1446 seasonal: unknown ECTI kind.", "1446 seasonal: unknown ECTI kind.")
    tax = Decimal(0)
    for kind in KINDS:
        v = ecti_before_filing_month.get(kind, "0")
        amt = money(v if isinstance(v, str) else str(v))
        if amt < 0:
            raise refuse('Form 1446', 'n/a', "1446 seasonal ECTI amounts cannot be negative.", "1446 seasonal ECTI amounts cannot be negative.")
        rate = Decimal(21 if corporate_partner else NONCORPORATE[kind]) / 100
        tax += amt / before * rate
    amount = (tax * through).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"amount": amount, "installment": max(ZERO, amount - prior)}
