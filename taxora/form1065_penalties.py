"""2025 Form 1065 penalty estimates: late filing (section 6698) and failure to furnish Schedules K-1 and K-3.

Source: Instructions for Form 1065 (2025), Penalties (irs.gov, read 2026-12-14):
- Late Filing of Return: $255 for each month or part of a month (for a maximum of 12 months) the failure
  continues, multiplied by the number of persons who were partners at any time during the tax year; the
  penalty applies to a return filed late (including extensions) or filed without the required information.
- Failure To Furnish Information Timely: $340 for each Schedule K-1 (and K-3) not furnished when due or with
  missing or incorrect information; for an intentional failure, the greater of $680 or 10% of the aggregate
  items required to be reported, with no limit; otherwise the yearly maximum is $4,098,500, or $1,366,000 for
  a partnership with gross receipts of $5,000,000 or less.
An estimate only: reasonable cause, first-time abatement, the 30-day and August 1 correction reductions
for information returns, and the yearly maximum shared with other information returns are reviewed
outside this module.
"""
import datetime

from .individual_payroll import WorkpaperError, cents, usd, guided

SOURCE = "Instructions for Form 1065 (2025), Penalties"
LATE_PER_PARTNER_MONTH = 25500
LATE_MAX_MONTHS = 12
FURNISH_EACH = 34000
FURNISH_INTENTIONAL_MIN = 68000
FURNISH_CAP_LARGE = 409850000
FURNISH_CAP_SMALL = 136600000
# Instructions for Form 1065 (2024), Penalties (i1065--2024.pdf, read 2026-12-24): $245 a partner-month;
# $330 a statement, $660 for intentional disregard; yearly maximum $3,987,000, or $1,329,000 at or below
# $5,000,000 of gross receipts.
AMOUNTS = {2025: {"late": LATE_PER_PARTNER_MONTH, "each": FURNISH_EACH, "intentional": FURNISH_INTENTIONAL_MIN,
                  "cap_large": FURNISH_CAP_LARGE, "cap_small": FURNISH_CAP_SMALL,
                  "source": SOURCE},
           2024: {"late": 24500, "each": 33000, "intentional": 66000, "cap_large": 398700000,
                  "cap_small": 132900000, "source": "Instructions for Form 1065 (2024), Penalties"}}


def _add_months(d, n):
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    last = (datetime.date(y + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(y, m, min(d.day, last))


def months_late(due, filed):
    """Months or parts of a month from the due date (with extensions) to the filing date."""
    if not isinstance(due, datetime.date) or not isinstance(filed, datetime.date):
        raise guided("Form 1065", "late filing penalty",
            "Give the due date and the filing date as dates.",
            "Pass the due date (with extensions) and the filing date as date values.")
    n = 0
    while _add_months(due, n) < filed:
        n += 1
    return n


def late_filing(*, tax_year, due_date_with_extensions, filed_on, partners_during_year):
    """Return the section 6698 late filing penalty estimate for a 2025 (or 2024) Form 1065."""
    if tax_year not in AMOUNTS:
        raise guided("Form 1065", "late filing penalty",
            "These penalty amounts are for 2024 and 2025 returns.",
            "Use this estimate only with tax_year 2024 or 2025; other years are not built.")
    a = AMOUNTS[tax_year]
    if type(partners_during_year) is not int or partners_during_year < 2:
        raise guided("Form 1065", "late filing penalty",
            "Count everyone who was a partner at any time during the year (at least 2).",
            "Set partners_during_year to a whole number of 2 or more.")
    months = min(LATE_MAX_MONTHS, months_late(due_date_with_extensions, filed_on))
    return {"months": months, "partners": partners_during_year,
            "penalty": usd(a["late"] * months * partners_during_year),
            "review": ["Check reasonable cause and first-time abatement before relying on this figure."]
            if months else [], "source": a["source"]}


def failure_to_furnish(*, tax_year, statements, intentional, gross_receipts_over_5_million, items_reported=None):
    """Return the Schedule K-1/K-3 furnishing penalty estimate.

    statements: count of Schedules K-1 (and K-3) not furnished on time or furnished with missing or incorrect
    information. items_reported: for an intentional failure, a list with the aggregate amount of items each
    statement had to report (decimal strings); the greater of $680 or 10% applies statement by statement.
    """
    if tax_year not in AMOUNTS:
        raise guided("Schedule K-1 (Form 1065)", "furnishing penalty",
            "These penalty amounts are for 2024 and 2025 returns.",
            "Use this estimate only with tax_year 2024 or 2025; other years are not built.")
    a = AMOUNTS[tax_year]
    if type(statements) is not int or statements < 0:
        raise guided("Schedule K-1 (Form 1065)", "furnishing penalty",
            "Count the statements as a whole number.",
            "Set statements to a whole number, 0 or more.")
    if type(intentional) is not bool or type(gross_receipts_over_5_million) is not bool:
        raise guided("Schedule K-1 (Form 1065)", "furnishing penalty",
            "Say whether the failure was intentional and whether gross receipts were over $5,000,000.",
            "Set intentional and gross_receipts_over_5_million to true or false.")
    if intentional:
        if items_reported is None:
            raise guided("Schedule K-1 (Form 1065)", "furnishing penalty",
                "An intentional failure needs the aggregate amount of items to be reported.",
                "Give items_reported with one aggregate amount for each statement.")
        if type(items_reported) is not list or len(items_reported) != statements:
            raise guided("Schedule K-1 (Form 1065)", "furnishing penalty",
                "Give the aggregate items to be reported for each statement, one amount each.",
                "Give items_reported as a list whose length equals statements.")
        penalty = sum(max(a["intentional"], (cents(v) + 5) // 10) for v in items_reported)
        cap = None
    else:
        if items_reported is not None:
            raise guided("Schedule K-1 (Form 1065)", "furnishing penalty",
                "The 10% measure applies only to an intentional failure.",
                "Remove items_reported, or set intentional to true if the failure was intentional.")
        cap = a["cap_large"] if gross_receipts_over_5_million else a["cap_small"]
        penalty = min(a["each"] * statements, cap)
    return {"statements": statements, "penalty": usd(penalty), "yearly_maximum": None if cap is None else usd(cap),
            "review": ["The yearly maximum is shared with the partnership's other information returns, and "
                       "corrections within 30 days or by August 1 can lower the amount."] if statements else [],
            "source": a["source"]}
