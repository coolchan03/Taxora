"""2025 Form 1120-H late filing and late payment penalty estimates.

Sources:
- Instructions for Form 1120-H (2025), Penalties (irs.gov, read 2026-12-14): 5% of the unpaid tax for each
  month or part of a month the return is late, up to 25%; for a return over 60 days late, a minimum of the
  smaller of the tax due or $525; late payment 1/2 of 1% of the unpaid tax for each month or part of a month,
  up to 25%; neither applies with reasonable cause. Estimated tax does not apply to an association electing
  Form 1120-H. Interest under section 6621 runs from the due date and is not figured here.
- 26 U.S.C. 6651(b)(1)-(2): the filing penalty is on the tax required to be shown less amounts paid by the
  payment due date; the payment penalty for each month is on the tax shown less amounts paid by the start of
  that month. 6651(c)(1): for a month both apply, the filing penalty is reduced by the payment penalty.
Payment is due by the original due date; Form 7004 extends only the time to file.
"""
import datetime

from .form1065_penalties import _add_months, months_late
from .individual_payroll import WorkpaperError, cents, usd

SOURCE = "Instructions for Form 1120-H (2025), Penalties; 26 U.S.C. 6651(b), (c)(1)"
MINIMUM = 52500


def _half_up(numerator, denominator):
    return (2 * numerator + denominator) // (2 * denominator)


def estimate(*, tax_year, original_due, filing_due, filed_on, tax, payments, as_of):
    """Estimate the late filing and late payment penalties.

    original_due: the return's original due date (when the tax is due). filing_due: the due date with any
    Form 7004 extension. tax: the tax required to be shown (decimal string). payments: list of
    {"date": date, "amount": str}. as_of: the date to figure the late payment penalty through.
    """
    if tax_year != 2025:
        raise WorkpaperError("These penalty amounts are for 2025 Forms 1120-H.")
    for d in (original_due, filing_due, filed_on, as_of):
        if not isinstance(d, datetime.date):
            raise WorkpaperError("Give the dates as dates.")
    if filing_due < original_due:
        raise WorkpaperError("The due date with extensions cannot be before the original due date.")
    owed = cents(tax)
    pays = []
    for p in payments:
        if type(p) is not dict or set(p) != {"date", "amount"} or not isinstance(p["date"], datetime.date):
            raise WorkpaperError("Each payment needs a date and an amount.")
        pays.append((p["date"], cents(p["amount"])))
    timely = sum(a for d, a in pays if d <= original_due)
    net = max(0, owed - timely)

    pay_months = {}
    total_pay = 0
    cap = _half_up(net * 25, 100)
    k = 0
    while True:
        start = _add_months(original_due, k)
        if start >= as_of:
            break
        unpaid = max(0, owed - sum(a for d, a in pays if d <= start))
        if not unpaid:
            break
        amount = min(_half_up(unpaid, 200), cap - total_pay)
        pay_months[start] = amount
        total_pay += amount
        k += 1

    months = min(5, months_late(filing_due, filed_on))
    per_month = _half_up(net * 5, 100)
    filing = 0
    for n in range(months):
        filing += max(0, per_month - pay_months.get(_add_months(filing_due, n), 0))
    late_over_60 = (filed_on - filing_due).days > 60
    if late_over_60:
        filing = max(filing, min(MINIMUM, net))
    review = []
    if filing or total_pay:
        review.append("Check reasonable cause before relying on these figures; interest under section 6621 is "
                      "charged separately from the due date.")
    if as_of < filed_on:
        review.append("The late payment figure runs only to the as-of date.")
    return {"unpaid_tax_at_due_date": usd(net), "months_late_filing": months, "late_filing_penalty": usd(filing),
            "late_payment_months": len(pay_months), "late_payment_penalty": usd(total_pay),
            "minimum_applied": late_over_60 and filing == min(MINIMUM, net) and filing > 0,
            "review": review, "source": SOURCE}
