"""Original and extended due dates for business returns (Form 7004 extensions).

Sources read on 2026-12-14:
- Form 7004 Due Dates chart, PY2025 (irs.gov/pub/irs-wi, dated 11/03/2025): Forms 1065, 1120-S and 8804 are
  due the 15th day of the 3rd month after the year ends; the Form 1120 series, Form 1120-H included, the 15th
  day of the 4th month, except a June 30 year end (September 15); Form 1041 the 15th day of the 4th month.
  A due date on a weekend or federal holiday moves to the next business day (the chart's asterisks, e.g.
  02/18/2025 after Presidents Day and 11/17/2025 after a Saturday).
- Instructions for Form 7004 (12/2025): 6 months of extension generally; 5 1/2 months for estates (other
  than bankruptcy estates) and trusts filing Form 1041; 7 months for C corporations with a June 30 year end
  for tax years beginning before January 1, 2026, and 6 months for those beginning in 2026. Form 7004 is due
  by the return's original due date and does not extend the time to pay.
- Instructions for Form 1120-H (2025), When To File: the 15th day of the 4th month, or the 3rd month for a
  fiscal year ending June 30, with a short tax year ending any time in June treated as ending June 30.
- 26 U.S.C. 7503: a last day on a Saturday, Sunday or legal holiday (including a legal holiday in the
  District of Columbia, such as DC Emancipation Day on April 16) moves to the next day that is none of these.

Not covered: the line 4 additional extension under 26 CFR 1.6081-5, foreign corporations, Form 1120-POL,
disaster postponements, and state holidays outside the District of Columbia.
"""
import calendar
import datetime

from .individual_payroll import WorkpaperError, guided

SOURCE = "Form 7004 Due Dates chart PY2025; Instructions for Form 7004 (12/2025); Instructions for Form 1120-H (2025); 26 U.S.C. 7503"
THIRD_MONTH = ("1065", "1120-S", "8804")
FOURTH_MONTH = ("1120", "1120-H", "1041")


def _nth_weekday(year, month, weekday, n):
    d = datetime.date(year, month, 1)
    d += datetime.timedelta(days=(weekday - d.weekday()) % 7)
    return d + datetime.timedelta(weeks=n - 1)


def _last_weekday(year, month, weekday):
    d = datetime.date(year, month, calendar.monthrange(year, month)[1])
    return d - datetime.timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d):
    if d.weekday() == 5:
        return d - datetime.timedelta(days=1)
    if d.weekday() == 6:
        return d + datetime.timedelta(days=1)
    return d


def legal_holidays(year):
    """Federal legal holidays and DC Emancipation Day for a year, actual and observed dates."""
    fixed = [datetime.date(year, 1, 1), datetime.date(year, 4, 16), datetime.date(year, 7, 4),
             datetime.date(year, 11, 11), datetime.date(year, 12, 25)]
    if year >= 2021:
        fixed.append(datetime.date(year, 6, 19))
    days = set(fixed) | {_observed(d) for d in fixed}
    days |= {_nth_weekday(year, 1, 0, 3), _nth_weekday(year, 2, 0, 3), _last_weekday(year, 5, 0),
             _nth_weekday(year, 9, 0, 1), _nth_weekday(year, 10, 0, 2), _nth_weekday(year, 11, 3, 4)}
    if (year - 1965) % 4 == 0:  # Inauguration Day is a legal holiday in the District of Columbia
        days.add(datetime.date(year, 1, 21) if datetime.date(year, 1, 20).weekday() == 6
                 else datetime.date(year, 1, 20))
    if datetime.date(year + 1, 1, 1).weekday() == 5:  # New Year's Day on a Saturday is observed Dec 31
        days.add(datetime.date(year, 12, 31))
    return days


def next_business_day(d):
    while d.weekday() >= 5 or d in legal_holidays(d.year):
        d += datetime.timedelta(days=1)
    return d


def _add_months(year, month, n):
    m = month - 1 + n
    return year + m // 12, m % 12 + 1


def due_dates(form, year_end, tax_year_begins):
    """Return the original and extended due dates (each moved past weekends and holidays) for a return."""
    if form not in THIRD_MONTH + FOURTH_MONTH:
        raise guided("Form 7004", "Form number",
            "Due dates are set up for Forms 1065, 1120-S, 8804, 1120, 1120-H and 1041.",
            "Choose one of the listed return forms.")
    if not isinstance(year_end, datetime.date) or not isinstance(tax_year_begins, datetime.date):
        raise guided("Form 7004", "Tax year dates",
            "Give the tax year's first and last days as dates.",
            "Pass the first and last days of the tax year as date values.")
    if not tax_year_begins <= year_end or (year_end - tax_year_begins).days > 371:
        raise guided("Form 7004", "Tax year dates",
            "The tax year's first and last days don't fit together.",
            "Check that the first day is not after the last day and the year is at most 53 weeks.")
    end = year_end
    notes = []
    june = end.month == 6 and form in ("1120", "1120-H")
    if june and form == "1120-H" and end.day != 30:
        notes.append("A short tax year ending in June is treated as ending June 30 (Instructions for Form 1120-H).")
    if end.day != calendar.monthrange(end.year, end.month)[1] and not (june and form == "1120-H"):
        notes.append("The year does not end on the last day of a month; check for a 52-53 week year.")
    months = 3 if form in THIRD_MONTH else 4
    extension = 6
    if june and tax_year_begins < datetime.date(2026, 1, 1):
        months, extension = 3, 7
        if form == "1120-H":
            notes.append("The 7-month extension is the one the Form 7004 instructions give C corporations with a "
                         "June 30 year end; confirm it for this association.")
    y, m = _add_months(end.year, end.month, months)
    original = datetime.date(y, m, 15)
    if form == "1041":
        ey, em = _add_months(y, m, 5)
        extended = datetime.date(ey, em, calendar.monthrange(ey, em)[1])
        notes.append("Estates (other than bankruptcy estates) and trusts get 5 1/2 months; bankruptcy estates and "
                     "Forms 1041-N and 1041-QFT get 6 months.")
    else:
        ey, em = _add_months(y, m, extension)
        extended = datetime.date(ey, em, 15)
    return {"form": form, "original_due_date": next_business_day(original).isoformat(),
            "form_7004_due": next_business_day(original).isoformat(),
            "extended_due_date": next_business_day(extended).isoformat(), "extension_months": (
                "5 1/2" if form == "1041" else str(extension)),
            "notes": notes + ["Form 7004 extends the time to file, not the time to pay."], "source": SOURCE}
