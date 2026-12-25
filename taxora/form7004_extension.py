"""Form 7004, Application for Automatic Extension of Time To File (Rev. December 2025): original and extended due dates for
Forms 1065, 1120-S, 1120 and 1041, and the Part II tax estimate lines.

Sources (pinned): f7004 and i7004 (Rev. December 2025), data/irs-v1b-sources-sha256.json: "the automatic extension period for time to
file is generally 6 months"; an estate or trust filing Form 1041 gets 5 1/2 months; a C corporation with a tax year ending June 30
beginning before January 1, 2026 gets 7 months (a short year ending anytime in June counts as June 30); the extension runs from the
regular due date of the return.
Regular due dates used (the instructions defer to each return's instructions): Form 1065 and Form 1120-S, the 15th day of the 3rd month
after the year end; Form 1120, the 15th day of the 4th month; Form 1041, the 15th day of the 4th month. A due date on a Saturday or
Sunday moves to the next Monday (a federal holiday is not handled here; none falls on these 2026 dates).
Part II: line 6 = tax estimate, line 7 = total payments and credits, line 8 balance due = 6 - 7, not below zero.
Refused (ValueError): an unknown form; Form 1120 with a June 30 year end (the 1120 rule for that year and the instructions' exceptions
aren't built); foreign corporations and partnerships with books outside the U.S. (lines 2 and 4 exceptions); a year end that isn't a
calendar month end; negative amounts; an unreviewed input.
Not built: Part I form code table beyond these four returns, Form 8868 for exempt organizations, the exception cases above.
"""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
MONTHS_TO_DUE = {"1065": 3, "1120-S": 3, "1120": 4, "1041": 4}


def _add_months(d, n):
    y, m = d.year + (d.month - 1 + n) // 12, (d.month - 1 + n) % 12 + 1
    return date(y, m, min(d.day, monthrange(y, m)[1]))


def _weekday_roll(d):
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def due_dates(form, year_end):
    if form not in MONTHS_TO_DUE:
        raise refuse('Form 7004', 'n/a', "Form 7004 supports forms 1065, 1120-S, 1120 and 1041 here.", "Form 7004 supports forms 1065, 1120-S, 1120 and 1041 here.")
    if year_end != date(year_end.year, year_end.month, monthrange(year_end.year, year_end.month)[1]):
        raise refuse('Form 7004', 'n/a', "Form 7004 the tax year must end on the last day of a month.", "Form 7004 the tax year must end on the last day of a month.")
    if form == "1120" and year_end.month == 6:
        raise refuse('Form 7004', 'n/a', "Form 7004 the June 30 year end rule for Form 1120 is not built.", "Form 7004 the June 30 year end rule for Form 1120 is not built.")
    first = date(year_end.year, year_end.month, 1)
    due = _weekday_roll(date(*_add_months(first, MONTHS_TO_DUE[form]).timetuple()[:2], 15))
    months = 5.5 if form == "1041" else 6
    if months == 6:
        ext = _weekday_roll(date(*_add_months(first, MONTHS_TO_DUE[form] + 6).timetuple()[:2], 15))
    else:
        base = _add_months(first, MONTHS_TO_DUE[form] + 5)
        ext = _weekday_roll(date(base.year, base.month, monthrange(base.year, base.month)[1]))
    return due, ext


def request(*, form, year_end, tax_estimate="0", payments="0", foreign_or_books_outside_us=False, reviewed):
    if reviewed is not True:
        raise refuse('Form 7004', 'n/a', "Form 7004 requires an explicitly reviewed input set.", "Form 7004 requires an explicitly reviewed input set.")
    if foreign_or_books_outside_us:
        raise refuse('Form 7004', 'n/a', "Form 7004 foreign corporation and books-outside-the-U.S. exceptions are not built.", "Form 7004 foreign corporation and books-outside-the-U.S. exceptions are not built.")
    est, pay = money(str(tax_estimate)), money(str(payments))
    if est < 0 or pay < 0:
        raise refuse('Form 7004', 'n/a', "Form 7004 amounts can't be negative.", "Form 7004 amounts can't be negative.")
    due, ext = due_dates(form, year_end)
    return {"form": form, "regular_due_date": due, "extended_due_date": ext, "line6": est, "line7": pay,
            "line8": max(ZERO, est - pay)}
