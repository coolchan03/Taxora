"""2025 Form 1120-H late filing and late payment penalty estimates.

Sources:
- Instructions for Form 1120-H (2025), Penalties (irs.gov, read 2026-12-14): 5% of the unpaid tax for each
  month or part of a month the return is late, up to 25%; for a return over 60 days late, a minimum of the
  smaller of the tax due or $525; late payment 1/2 of 1% of the unpaid tax for each month or part of a month,
  up to 25%; neither applies with reasonable cause. Estimated tax does not apply to an association electing
  Form 1120-H. Underpayment interest under sections 6601, 6621, and 6622 is computed only when reviewed
  quarterly rates are supplied. Interest on an assessed section 6651(a)(2) late-payment penalty can be
  computed from a reviewed notice deadline and penalty-specific payment allocations under section 6601(e)(2);
  section 6651(a)(1) late-filing additions are excluded. General payment-allocation ordering remains open.
- 26 U.S.C. 6651(b)(1)-(2): the filing penalty is on the tax required to be shown less amounts paid by the
  payment due date; the payment penalty for each month is on the tax shown less amounts paid by the start of
  that month. 6651(c)(1): for a month both apply, the filing penalty is reduced by the payment penalty.
Payment is due by the original due date; Form 7004 extends only the time to file.
"""
import datetime

from .form1065_penalties import _add_months, months_late
from .individual_payroll import WorkpaperError, cents, usd, digest as interest_digest, guided
from .irs_interest import compute as compute_interest

SOURCE = "Instructions for Form 1120-H (2025), Penalties; 26 U.S.C. 6651(b), (c)(1)"
PENALTY_INTEREST_SOURCE = "26 U.S.C. 6601(a), (e)(2); 26 C.F.R. 301.6601-1(f)"
MINIMUM = 52500


def _half_up(numerator, denominator):
    return (2 * numerator + denominator) // (2 * denominator)


def interest_on_assessed_late_payment_penalty(*, tax_year, penalty, notice_date, payment_due_date,
                                               payments, as_of, interest_rates, source_id, reviewed):
    """Compute section 6601 interest on an assessed 6651(a)(2) HOA penalty.

    The caller supplies the notice's actual payment deadline (which incorporates the
    applicable 21-calendar-day or 10-business-day period) and payment allocations
    specifically to this penalty. The late-filing addition under 6651(a)(1) is excluded.
    """
    if tax_year != 2025 or reviewed is not True:
        raise guided("Form 1120-H penalties", "Penalty notice review",
            "Review the 2025 assessed late-payment penalty and notice.",
            "Review the assessed late-payment penalty and notice.")
    if type(source_id) is not str or not source_id.strip() or source_id != source_id.strip():
        raise guided("Form 1120-H penalties", "Penalty notice",
            "Identify the reviewed penalty notice with a source ID.",
            "Give the reviewed notice a source ID.")
    for value in (notice_date, payment_due_date, as_of):
        if not isinstance(value, datetime.date):
            raise guided("Form 1120-H penalties", "Penalty dates",
                "Penalty-interest dates must be dates from the IRS notice or review.",
                "Enter the dates from the IRS notice as date values.")
    if payment_due_date < notice_date:
        raise guided("Form 1120-H penalties", "Payment deadline",
            "The penalty payment deadline cannot precede the notice date.",
            "Enter a payment deadline on or after the notice date.")
    amount = cents(penalty)
    if amount <= 0:
        raise guided("Form 1120-H penalties", "Assessed penalty",
            "The assessed late-payment penalty must be positive.",
            "Enter the positive penalty amount from the notice.")
    if type(payments) is not list:
        raise guided("Form 1120-H penalties", "Payment allocations",
            "Give penalty-specific payment allocations as a list.",
            "Supply the allocations as a list.")
    normalized = []
    for item in payments:
        if (type(item) is not dict or set(item) != {"date", "amount", "source_id"}
                or not isinstance(item["date"], datetime.date)
                or type(item["source_id"]) is not str or not item["source_id"].strip()):
            raise guided("Form 1120-H penalties", "Payment allocations",
                "Each penalty allocation needs a date, amount, and source ID.",
                "Give each allocation a date, amount and source ID.")
        payment = cents(item["amount"])
        if payment <= 0 or item["date"] < notice_date:
            raise guided("Form 1120-H penalties", "Payment allocations",
                "Penalty allocations must be positive and dated on or after the notice.",
                "Use positive amounts dated on or after the notice.")
        normalized.append((item["date"], payment, item["source_id"]))
    if sum((n for _, n, _ in normalized), 0) > amount:
        raise guided("Form 1120-H penalties", "Payment allocations",
            "Penalty-specific payments exceed the assessed penalty.",
            "Lower the allocations to no more than the assessed penalty.")
    if as_of <= payment_due_date:
        return {"interest": "0.00", "status": "notice payment deadline has not passed",
                "source": PENALTY_INTEREST_SOURCE, "notice_source_id": source_id}
    remaining = amount - sum((n for d, n, _ in normalized if d <= payment_due_date), 0)
    if remaining <= 0:
        return {"interest": "0.00", "status": "penalty paid by notice deadline",
                "source": PENALTY_INTEREST_SOURCE, "notice_source_id": source_id}
    end = as_of
    # A payment after the as-of date is not in the review period.
    applicable = [(d, n, sid) for d, n, sid in normalized if d <= end]
    q = {"start_date": notice_date.isoformat(), "end_date": end.isoformat(),
         "amounts": [{"date": notice_date.isoformat(), "kind": "amount_due", "amount": usd(amount),
                      "source_id": source_id}],
         "rates": interest_rates, "source_id": f"hoa-penalty-interest-{source_id}", "reviewed": True}
    q["amounts"].extend({"date": d.isoformat(), "kind": "payment", "amount": usd(n), "source_id": sid}
                        for d, n, sid in applicable)
    result = compute_interest(q, interest_digest(q))
    return {"interest": result["interest"], "balance_with_interest": result["balance_with_interest"],
            "segments": result["segments"], "review_notes": result["review_notes"],
            "sources": [PENALTY_INTEREST_SOURCE, *result["sources"]],
            "notice_source_id": source_id,
            "status": "calculated from reviewed notice, allocations, and quarterly rates"}


def estimate(*, tax_year, original_due, filing_due, filed_on, tax, payments, as_of, interest_rates=None,
             assessed_penalty_interest=None):
    """Estimate the late filing and late payment penalties.

    original_due: the return's original due date (when the tax is due). filing_due: the due date with any
    Form 7004 extension. tax: the tax required to be shown (decimal string). payments: list of
    {"date": date, "amount": str}. as_of: the date to figure the late payment penalty through. Optional
    interest_rates are quarterly reviewed rate records accepted by taxora.irs_interest.
    """
    if tax_year != 2025:
        raise guided("Form 1120-H penalties", "Tax year",
            "These penalty amounts are for 2025 Forms 1120-H.",
            "Use these estimates only for 2025 Form 1120-H.")
    for d in (original_due, filing_due, filed_on, as_of):
        if not isinstance(d, datetime.date):
            raise guided("Form 1120-H penalties", "Dates",
                "Give the dates as dates.",
                "Pass the due, filed and as-of dates as date values.")
    if filing_due < original_due:
        raise guided("Form 1120-H penalties", "Extended due date",
            "The due date with extensions cannot be before the original due date.",
            "Enter an extended due date on or after the original due date.")
    owed = cents(tax)
    pays = []
    for p in payments:
        if type(p) is not dict or set(p) != {"date", "amount"} or not isinstance(p["date"], datetime.date):
            raise guided("Form 1120-H penalties", "Payments",
                "Each payment needs a date and an amount.",
                "Give each payment a date and an amount.")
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
    result = {"unpaid_tax_at_due_date": usd(net), "months_late_filing": months,
              "late_filing_penalty": usd(filing), "late_payment_months": len(pay_months),
              "late_payment_penalty": usd(total_pay),
              "minimum_applied": late_over_60 and filing == min(MINIMUM, net) and filing > 0,
              "review": review, "source": SOURCE}
    if not net or as_of <= original_due:
        result.update(interest="0.00", interest_status="no post-due unpaid tax period")
    elif interest_rates is None:
        result.update(interest=None, interest_status="not calculated; reviewed quarterly rates are required")
    else:
        interest_input = {
            "start_date": original_due.isoformat(), "end_date": as_of.isoformat(),
            "amounts": [{"date": original_due.isoformat(), "kind": "amount_due", "amount": usd(net),
                         "source_id": "hoa-tax-due"}],
            "rates": interest_rates, "source_id": "hoa-tax-2025-interest", "reviewed": True,
        }
        interest_input["amounts"].extend(
            {"date": d.isoformat(), "kind": "payment", "amount": usd(a),
             "source_id": f"hoa-payment-{i + 1}"}
            for i, (d, a) in enumerate(pays) if original_due < d <= as_of and a
        )
        interest_result = compute_interest(interest_input, interest_digest(interest_input))
        result.update(interest=interest_result["interest"],
                      interest_balance=interest_result["balance_with_interest"],
                      interest_segments=interest_result["segments"],
                      interest_review=interest_result["review_notes"],
                      interest_sources=interest_result["sources"],
                      interest_status="calculated from reviewed quarterly rates")
    if assessed_penalty_interest is not None:
        expected = {"penalty", "notice_date", "payment_due_date", "payments", "interest_rates",
                    "source_id", "reviewed"}
        if type(assessed_penalty_interest) is not dict or set(assessed_penalty_interest) != expected:
            raise guided("Form 1120-H penalties", "Assessed penalty interest",
                "Assessed-penalty interest needs the notice, deadline, allocations, rates, and review.",
                "Supply the notice, deadline, allocations, rates and review together.")
        result["assessed_late_payment_penalty_interest"] = interest_on_assessed_late_payment_penalty(
            tax_year=tax_year, **assessed_penalty_interest, as_of=as_of)
    return result
