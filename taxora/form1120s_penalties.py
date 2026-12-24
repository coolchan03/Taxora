"""Form 1120-S penalty estimates for 2024 and 2025: late filing, late payment and failure to furnish K-1s.

Sources: Instructions for Form 1120-S (2025) and (2024), Penalties (i1120s--2025.pdf, i1120s--2024.pdf,
read 2026-12-24):
- Late filing of return: for a return with no tax due, $255 (2025; $245 for 2024) for each month or part
  of a month, up to 12 months, multiplied by the persons who were shareholders at any time during the
  year. If tax is due, that amount "plus 5% of the unpaid tax for each month or part of a month the
  return is late, up to a maximum of 25% of the unpaid tax"; for a return more than 60 days late the
  minimum is the smaller of the tax due or $525 (returns required to be filed in 2026; $510 in 2025).
- Late payment of tax: 1/2 of 1% of the unpaid tax for each month or part of a month, up to 25%.
- Failure to furnish information timely: $340 (2025; $330 for 2024) for each Schedule K-1 (and K-3);
  intentional disregard: the greater of $680 ($660) or 10% of the aggregate items required to be
  reported.
- 26 U.S.C. 6651(c)(1): the late-filing addition under 6651(a)(1) is reduced by the late-payment
  addition under 6651(a)(2) for any month to which both apply.
An estimate only: reasonable cause, first-time abatement, payments made after the due date (the unpaid
tax here is one amount for the whole period), the yearly maximum shared with other information returns
under section 6722 and the 30-day and August 1 corrections are reviewed outside this module.
"""
from .form1065_penalties import months_late
from .individual_payroll import cents, usd, guided

AMOUNTS = {2025: {"per_month": 25500, "minimum": 52500, "each": 34000, "intentional": 68000,
                  "source": "Instructions for Form 1120-S (2025), Penalties"},
           2024: {"per_month": 24500, "minimum": 51000, "each": 33000, "intentional": 66000,
                  "source": "Instructions for Form 1120-S (2024), Penalties"}}
FORM = "Form 1120-S"


def _part(cents_amount, num, den):
    """cents_amount x num / den, rounded half up to the cent."""
    return (2 * cents_amount * num + den) // (2 * den)


def _year(tax_year):
    if type(tax_year) is not int or tax_year not in AMOUNTS:
        raise guided(FORM, "penalties", "These penalty amounts are for 2024 and 2025 returns.",
                     "Use tax_year 2024 or 2025.")
    return AMOUNTS[tax_year]


def late_filing_and_payment(*, tax_year, due_date, extended_due_date, filed_on, paid_on, unpaid_tax,
                            shareholders_during_year):
    """Late filing (sections 6699 and 6651(a)(1)) and late payment (6651(a)(2)) estimates.

    due_date: the unextended due date (tax is due then); extended_due_date: the filing due date
    including extensions (the same date when there is no extension); unpaid_tax: the tax not paid by
    due_date, in dollars and cents, paid in full on paid_on.
    """
    a = _year(tax_year)
    if type(shareholders_during_year) is not int or shareholders_during_year < 1:
        raise guided(FORM, "late filing penalty", "Count everyone who was a shareholder at any time during the year.",
                     "Set shareholders_during_year to a whole number of 1 or more.")
    if extended_due_date < due_date:
        raise guided(FORM, "late filing penalty", "The extended due date can't be before the due date.",
                     "Enter the due date including extensions.")
    tax = cents(unpaid_tax)
    if tax < 0:
        raise guided(FORM, "late filing penalty", "Unpaid tax can't be negative.", "Enter 0 or more.")
    if tax and paid_on is None:
        raise guided(FORM, "late payment penalty", "Give the date the unpaid tax was paid.", "Enter paid_on.")
    file_months = months_late(extended_due_date, filed_on)
    capped = min(file_months, 12)
    per_shareholder = a["per_month"] * capped * shareholders_during_year
    pay_months = min(months_late(due_date, paid_on), 50) if tax else 0   # 50 x 1/2% = 25%
    pay = min(_part(tax, pay_months, 200), _part(tax, 1, 4))
    # 6651(a)(1) runs from the filing due date (including extensions): 5% a month, up to 25%.
    file_pct_months = min(file_months, 5)
    file_tax = min(_part(tax, file_pct_months, 20), _part(tax, 1, 4))
    # 6651(c)(1): for months covered by both, the filing addition is reduced by the payment addition.
    both = 0
    if tax and file_months:
        from .form1065_penalties import _add_months
        for m in range(1, file_pct_months + 1):
            start = _add_months(extended_due_date, m - 1)
            if start < paid_on and months_late(due_date, start) < 50:
                both += 1
    file_tax = max(file_tax - _part(tax, both, 200), 0)
    # The 60-day minimum is the floor of the 6651(a)(1) addition (the flush language of section 6651(a)),
    # read here as applying to that addition and not to the per-shareholder amount.
    late_60 = (filed_on - extended_due_date).days > 60
    minimum = min(tax, a["minimum"]) if late_60 and tax else 0
    file_tax = max(file_tax, minimum)
    file_total = per_shareholder + file_tax if file_months else 0
    return {"tax_year": tax_year, "months_late_filing": file_months, "months_late_payment": pay_months,
            "per_shareholder_penalty": usd(per_shareholder if file_months else 0),
            "late_filing_on_unpaid_tax": usd(file_tax if file_months else 0),
            "late_filing_total": usd(file_total), "late_payment": usd(pay),
            "total": usd(file_total + pay),
            "review": ["Check reasonable cause and first-time abatement before relying on these figures; "
                       "interest on the unpaid tax is separate."] if file_months or pay else [],
            "source": a["source"] + "; 26 U.S.C. 6651(c)(1)"}


def failure_to_furnish(*, tax_year, statements, intentional, items_reported=None):
    """Schedule K-1 (and K-3) furnishing penalty estimate, before any section 6722 yearly maximum."""
    a = _year(tax_year)
    if type(statements) is not int or statements < 0 or type(intentional) is not bool:
        raise guided("Schedule K-1 (Form 1120-S)", "furnishing penalty",
                     "Count the statements as a whole number and say whether the failure was intentional.",
                     "Set statements to 0 or more and intentional to true or false.")
    if intentional:
        if type(items_reported) is not list or len(items_reported) != statements:
            raise guided("Schedule K-1 (Form 1120-S)", "furnishing penalty",
                         "An intentional failure needs one aggregate amount of items for each statement.",
                         "Give items_reported as a list whose length equals statements.")
        penalty = sum(max(a["intentional"], (cents(v) + 5) // 10) for v in items_reported)
    else:
        if items_reported is not None:
            raise guided("Schedule K-1 (Form 1120-S)", "furnishing penalty",
                         "The 10% measure applies only to an intentional failure.", "Remove items_reported.")
        penalty = a["each"] * statements
    return {"tax_year": tax_year, "statements": statements, "penalty": usd(penalty),
            "review": ["The section 6722 yearly maximum, shared with other information returns, and corrections "
                       "within 30 days or by August 1 are not applied here."] if statements else [],
            "source": a["source"]}
