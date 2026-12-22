"""Interest on an underpayment of tax, compounded daily (sections 6601, 6621 and 6622).

Sources: Rev. Rul. 2025-07 (irs.gov/pub/irs-drop/rr-25-07.pdf, read 2026-12-14): the IRS sets
the underpayment rate each calendar quarter (7 percent for the quarter beginning April 1, 2025;
9 percent for large corporate underpayments), and interest under section 6621 is compounded
daily under section 6622; the daily compound factors are published by day count in a "365 Day
Year" table and a "366 Day Year" table (for 0.5 percent, 1 day 0.000013699 and 2 days
0.000027397, which is (1 + 0.005/365)^d - 1).

The quarterly rates are reviewed inputs, each with the revenue ruling it came from, because
which rate applies (the regular rate, the large corporate rate, or the rate with 5 percentage
points in place of 3 for a section 6226 push-out) depends on facts Taxora does not decide.
Interest runs from the start date (usually the return's due date without extensions) to the
end date; each day after the start date through the end date accrues at the rate of its
quarter, divided by the number of days in its year (the ruling prints both a 365-day and a
366-day table but does not say when each applies; using the 366-day table for days in a leap
year is Taxora's reading and is flagged for review). Payments and further amounts due take
effect at the end of their day. The figure is exact to many places and rounded half-up to the
cent only at the end; the IRS's own figure can differ by a few cents. Interest on penalties and
the order in which payments are applied to tax, penalties and interest are not figured.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext

from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, guided

SOURCE = "26 U.S.C. 6601, 6621, 6622; Rev. Rul. 2025-07 (daily compound factor tables)"
ROOT = ("start_date", "end_date", "amounts", "rates", "source_id", "reviewed")
AMOUNT = ("date", "kind", "amount", "source_id")
RATE = ("quarter_start", "annual_percent", "ruling")
KINDS = ("amount_due", "payment")


def _day(v, what):
    try:
        if type(v) is str and len(v) == 10:
            d = datetime.date.fromisoformat(v)
            if d.isoformat() == v:
                return d
    except ValueError:
        pass
    raise guided("Underpayment interest", what,
        f"{what} must be a YYYY-MM-DD date.",
        "Enter " + what + " as a valid YYYY-MM-DD calendar date.")


def _quarter(d):
    return datetime.date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)


def _next_quarter(q):
    return datetime.date(q.year + (q.month == 10), 1 if q.month == 10 else q.month + 3, 1)


def _year_days(y):
    return 366 if y % 4 == 0 and (y % 100 != 0 or y % 400 == 0) else 365


def factor(annual_percent, days, year_days):
    """The daily compound factor (1 + r/n)^days - 1, as in the IRS tables (rounded to 9 places there)."""
    with localcontext() as c:
        c.prec = 50
        r = Decimal(annual_percent) / 100
        return (1 + r / year_days) ** days - 1


def compute(q, expected_digest):
    """Return the balance with interest at end_date and the interest that accrued."""
    if type(expected_digest) is not str or digest(q) != expected_digest:
        raise guided("Underpayment interest", "Review digest",
            "Interest input changed after review.",
            "Review the changed interest input again and recompute its digest.")
    shape(q, ROOT)
    reviewed(q["reviewed"])
    ident(q["source_id"])
    start = _day(q["start_date"], "Start date")
    end = _day(q["end_date"], "End date")
    if end < start:
        raise guided("Underpayment interest", "End date",
            "The end date is before the start date.",
            "Enter an end date on or after the start date.")

    rates = {}
    for r in rows(q["rates"], 400):
        shape(r, RATE)
        qs = _day(r["quarter_start"], "Quarter start")
        if qs != _quarter(qs):
            raise guided("Underpayment interest", "Rate quarter",
                "A rate's quarter_start is January 1, April 1, July 1 or October 1.",
                "Set quarter_start to January 1, April 1, July 1 or October 1.")
        if qs in rates:
            raise guided("Underpayment interest", "Rate quarter",
                "A quarter has two rates.",
                "Keep only one rate for each quarter.")
        p = r["annual_percent"]
        if type(p) is not str or not p.replace(".", "", 1).isdigit() or not 0 <= Decimal(p) <= 30:
            raise guided("Underpayment interest", "Annual rate",
                "Give each annual rate as a percent string such as 7 or 4.5.",
                "Enter annual_percent as a plain string from 0 to 30, such as 7 or 4.5.")
        if type(r["ruling"]) is not str or not 3 <= len(r["ruling"]) <= 60:
            raise guided("Underpayment interest", "Revenue ruling",
                "Name the revenue ruling that set each quarter's rate.",
                "Enter the revenue ruling name, 3 to 60 characters.")
        rates[qs] = Decimal(p)

    events = {}
    principal = 0
    for a in rows(q["amounts"], 1000):
        shape(a, AMOUNT)
        d = _day(a["date"], "Amount date")
        ident(a["source_id"])
        if a["kind"] not in KINDS:
            raise guided("Underpayment interest", "Amount kind",
                "Each amount is an amount_due or a payment.",
                "Set each entry's kind to amount_due or payment.")
        n = cents(a["amount"])
        if not n:
            raise guided("Underpayment interest", "Amount",
                "Leave out zero amounts.",
                "Remove the zero entry or enter its amount.")
        if not start <= d <= end:
            raise guided("Underpayment interest", "Entry date",
                "Amounts and payments fall between the start and end dates.",
                "Date each amount and payment within the start and end dates, or change those dates.")
        events.setdefault(d, []).append(n if a["kind"] == "amount_due" else -n)
        principal += n if a["kind"] == "amount_due" else 0
    if not any(x > 0 for x in events.get(start, [])):
        raise guided("Underpayment interest", "Start date",
            "Start with the amount due on the start date.",
            "Add an amount_due dated on the start date.")

    used = set()
    with localcontext() as c:
        c.prec = 50
        balance = Decimal(0)
        accrued = Decimal(0)
        segments = []
        day = start
        while True:
            for n in events.get(day, []):
                balance += Decimal(n) / 100
                if balance < 0:
                    raise guided("Underpayment interest", "Payments",
                        f"Payments on {day.isoformat()} are more than the balance with interest; "
                                         "the overpayment is not figured here.",
                        "Reduce or remove the payments that exceed the balance; figure the overpayment separately.")
            if day == end:
                break
            # Run to the end of the next day's quarter (quarters never cross a year), the next date with
            # an amount or payment, or the end date, whichever comes first.
            first = day + datetime.timedelta(days=1)
            stop = min(end, _next_quarter(_quarter(first)) - datetime.timedelta(days=1),
                       min((d for d in events if d > day), default=end))
            qs = _quarter(first)
            if qs not in rates:
                raise guided("Underpayment interest", "Rates",
                    f"No reviewed underpayment rate for the quarter starting {qs.isoformat()}.",
                    "Add the reviewed rate and ruling for the quarter this message names.")
            used.add(qs)
            days = (stop - day).days
            f = factor(rates[qs], days, _year_days(first.year))
            growth = balance * f
            segments.append({"from": first.isoformat(), "through": stop.isoformat(), "days": days,
                             "annual_percent": str(rates[qs]), "year_days": _year_days(first.year),
                             "balance_before": str(balance.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                             "interest": str(growth.quantize(Decimal("0.01"), ROUND_HALF_UP))})
            balance += growth
            accrued += growth
            day = stop
        total = int((balance * 100).quantize(Decimal(1), ROUND_HALF_UP))
        interest = int((accrued * 100).quantize(Decimal(1), ROUND_HALF_UP))
    unused = sorted(set(rates) - used)
    notes = ["Interest on penalties and the order payments are applied to tax, penalties and interest are "
             "not figured; the IRS's own computation can differ by a few cents."]
    if any(seg["year_days"] == 366 for seg in segments):
        notes.append("Days in a leap year use the 366-day factor; confirm that against the IRS computation.")
    if unused:
        notes.append("Rates given for quarters outside the period: "
                     + ", ".join(d.isoformat() for d in unused) + ".")
    return {"start_date": q["start_date"], "end_date": q["end_date"], "amounts_due": usd(principal),
            "interest": usd(interest), "balance_with_interest": usd(total), "segments": segments,
            "review_notes": notes, "sources": [SOURCE], "input_digest": expected_digest}
