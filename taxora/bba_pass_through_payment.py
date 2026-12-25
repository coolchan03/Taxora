"""Form 8985 pass-through partner payment: imputed underpayment, penalty and daily compounded interest for a
pass-through partner that pays instead of pushing out.

Source (read 2026-12-17; IRS Instructions for Form 8985, Rev. December 2024, https://www.irs.gov/pub/irs-pdf/
i8985.pdf, SHA-256 prefix eee9ff3b674b9745; no 2025 file exists, this revision is the one in force): "Pass-Through
Partners That Make a Payment" and "Example calculation of amount due, penalty, and interest by pass-through partner".
  IU = total reviewed year adjustments net of approved modifications x the highest income tax rate in effect on the
  last day of the reviewed year (figured as an IU under Regulations section 301.6225-1);
  penalty = IU x the section 6662 rate shown in Part V of the Form 8986 received (20% in the instructions' example);
  interest runs on IU plus penalty from the due date of the pass-through partner's first affected year return (or the
  extended date if it filed an extension) and compounds daily until paid, at the section 6621(a)(2) underpayment
  rate with five percentage points substituted for three for an audited partnership (an AAR payment uses the rate
  without that substitution): short-term federal rate + 5 points (audit) or + 3 points (AAR).
  The instructions' example, reproduced in the tests: 100,000 x 37% = 37,000; x 20% = 7,400; 44,400; 7.5% from
  03/15/2025 to 04/01/2028 (1,113 days, daily rate = annual rate / 365) = 11,407.85, shown there as $11,408.
The short-term federal rate by period, the highest rate, the penalty rate and the dates are reviewed inputs: this
module doesn't look up published rates. Interest is compounded each day at annual rate / 365 over the periods given.

Refused (ValueError): an adjustment, rate or penalty rate below zero; a rate above 1; periods that don't cover the
dates from the start to the payment date without gaps or overlaps; a payment date not after the start date; kind
other than "audit" or "aar"; adjustments that are zero or less (no IU, which are taken into account differently,
not paid here); an unreviewed input set.
Not built: the netting and grouping of the adjustments (use taxora.imputed_underpayment), modifications,
Form 8985 Part IV, the Form 8985-V voucher, and push-out.
"""
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
POINTS = {"audit": Decimal("0.05"), "aar": Decimal("0.03")}


def _rate(label, value):
    if not isinstance(value, str):
        raise refuse('Bba Pass Through Payment', 'n/a', f"Form 8985 {label} must be an exact decimal string.", f"Form 8985 {label} must be an exact decimal string.")
    r = Decimal(value)
    if r < 0 or r > 1:
        raise refuse('Bba Pass Through Payment', 'n/a', f"Form 8985 {label} must be between 0 and 1.", f"Form 8985 {label} must be between 0 and 1.")
    return r


def pass_through_payment(*, kind, total_netted_adjustments, highest_rate, penalty_rate, start, paid,
                         short_term_periods, reviewed):
    """short_term_periods: [(first_day, last_day, annual_short_term_rate_string)] covering start..paid-1."""
    if reviewed is not True:
        raise refuse('Bba Pass Through Payment', 'n/a', "Form 8985 payment requires an explicitly reviewed input set.", "Form 8985 payment requires an explicitly reviewed input set.")
    if kind not in POINTS:
        raise refuse('Bba Pass Through Payment', 'n/a', "Form 8985 payment kind must be 'audit' or 'aar'.", "Form 8985 payment kind must be 'audit' or 'aar'.")
    adj = money(total_netted_adjustments if isinstance(total_netted_adjustments, str)
                else str(total_netted_adjustments))
    if adj <= 0:
        raise refuse('Bba Pass Through Payment', 'n/a', "Form 8985: adjustments of zero or less produce no imputed underpayment to pay.", "Form 8985: adjustments of zero or less produce no imputed underpayment to pay.")
    iu = (adj * _rate("highest rate", highest_rate)).quantize(CENT, rounding=ROUND_HALF_UP)
    penalty = (iu * _rate("penalty rate", penalty_rate)).quantize(CENT, rounding=ROUND_HALF_UP)
    base = iu + penalty
    if not (isinstance(start, date) and isinstance(paid, date)) or paid <= start:
        raise refuse('Bba Pass Through Payment', 'n/a', "Form 8985: the payment date must be after the interest start date.", "Form 8985: the payment date must be after the interest start date.")
    covered = {}
    for first, last, rate in short_term_periods:
        if not (isinstance(first, date) and isinstance(last, date)) or last < first:
            raise refuse('Bba Pass Through Payment', 'n/a', "Form 8985: each rate period needs a first and last day in order.", "Form 8985: each rate period needs a first and last day in order.")
        annual = _rate("short-term rate", rate) + POINTS[kind]
        d = first
        while d <= last:
            if d in covered:
                raise refuse('Bba Pass Through Payment', 'n/a', "Form 8985: rate periods overlap.", "Form 8985: rate periods overlap.")
            covered[d] = annual
            d += timedelta(days=1)
    with localcontext() as ctx:
        ctx.prec = 40
        balance = Decimal(base)
        d = start
        while d < paid:
            if d not in covered:
                raise refuse('Bba Pass Through Payment', 'n/a', "Form 8985: rate periods leave a gap between the start and payment dates.", "Form 8985: rate periods leave a gap between the start and payment dates.")
            balance *= 1 + covered[d] / 365
            d += timedelta(days=1)
        interest = (balance - base).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"imputed_underpayment": iu, "penalty": penalty, "iu_and_penalty": base, "interest": interest,
            "total_due": base + interest, "days": (paid - start).days}
