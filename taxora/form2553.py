"""Form 2553 (Rev. December 2017), Election by a Small Business Corporation: timing, consents and the
natural business year test.

Sources (niche manifest): f2553 Rev. 12-2017 and i2553 (December 2020), irs.gov/pub/irs-pdf, read 2026-12-24;
Rev. Proc. 2006-46, sections 5.07 and 5.08 (2006-45 I.R.B. 859, irs.gov/irb/2006-45_IRB, read 2026-12-24).
  - When To Make the Election: "No more than 2 months and 15 days after the beginning of the tax year the
    election is to take effect, or at any time during the tax year preceding" it. "The 2-month period begins on
    the day of the month the tax year begins and ends with the close of the day before the numerically
    corresponding day of the second calendar month following that month. If there is no corresponding day,
    use the close of the last day of the calendar month." The 15 days follow.
  - Relief for Late Elections: among the conditions, Form 2553 "will be filed within 3 years and 75 days of the
    date entered on line E" (reasonable cause and the other conditions are the preparer's reviewed answers).
  - Item E: filed before the effective date, "only shareholders who own stock on the day the election is made
    need to consent"; filed on or after it, "all shareholders or former shareholders who owned stock at any
    time during the period beginning on the effective date ... and ending on the day the election is made".
  - Rev. Proc. 2006-46 section 5.07: the 25-percent gross receipts test is met if, for the 12-month period
    ending with the last month of the requested year and for the two preceding 12-month periods, the last 2
    months' gross receipts from sales and services are 25% or more of the 12 months'; the requested year fails
    if any other year end that also meets the test has a higher average of the three percentages (rounded to
    1/100 of a percent); 47 months of gross receipts are needed. Section 5.08: an ownership tax year is the
    year of shareholders holding more than 50% of the shares on the first day of the first effective year.
The rule in section 7503 for a deadline on a weekend or holiday isn't applied here: the deadline is the date
the instructions give. Calculations only; not a printable form.
"""
import calendar
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Form 2553"
SOURCES = {"f2553--rev12-2017.pdf": "b462579a45e4ce3877019b02ee159b11d5abee6e71a5a8c9d9271daa7ec25b66",
           "i2553--dec2020.pdf": "763b540a616086edcecf3a87d5edf98dff1e05704299a9736a42a918435cd4d3"}
ZERO = Decimal("0.00")


def _fail(line, message, fix):
    raise refuse(FORM, line, message, fix)


def _date(label, value):
    try:
        d = date.fromisoformat(value) if type(value) is str else None
    except ValueError:
        d = None
    if d is None:
        _fail(label, f"{label} needs a date as YYYY-MM-DD.", f"Enter {label} as YYYY-MM-DD.")
    return d


def deadline(tax_year_begins):
    """The last day to file for an election effective for the tax year beginning on that date."""
    begins = _date("Item E", tax_year_begins) if type(tax_year_begins) is str else tax_year_begins
    m = begins.month + 2
    y = begins.year + (m - 1) // 12
    m = (m - 1) % 12 + 1
    last = calendar.monthrange(y, m)[1]
    end_two_months = date(y, m, begins.day) - timedelta(days=1) if begins.day <= last else date(y, m, last)
    return end_two_months + timedelta(days=15)


def _add_years(d, n):
    try:
        return d.replace(year=d.year + n)
    except ValueError:
        return d.replace(year=d.year + n, day=28)


def timing(*, effective_date, filed_on, tax_year_ends):
    """Whether a Form 2553 filed on a date is timely for item E, and the late-election window.

    Returns {"deadline", "timely", "late_relief_window_ends", "within_late_relief_window", "next_tax_year_note"}.
    """
    e = _date("Item E", effective_date)
    f = _date("filed on", filed_on)
    end = _date("tax year ends", tax_year_ends)
    if not e < end or (end - e).days > 371:
        _fail("Item E", "The tax year that item E begins must end after it and within a year.", "Check the dates.")
    due = deadline(e)
    preceding_year = f < e
    timely = preceding_year or f <= due
    window = _add_years(e, 3) + timedelta(days=75)
    note = None
    if not timely and f <= end:
        note = ("Filed after the deadline but during the tax year, the election is treated as made for the next tax "
                "year unless late-election relief applies (section 1362(b)(3)).")
    return {"deadline": due.isoformat(), "timely": timely, "late_relief_window_ends": window.isoformat(),
            "within_late_relief_window": (not timely) and f <= window, "next_tax_year_note": note}


def consents(*, effective_date, filed_on, holdings):
    """Who must consent (column J): holdings are {shareholder: [{"from", "to"}]} with to null while held."""
    e = _date("Item E", effective_date)
    f = _date("filed on", filed_on)
    if type(holdings) is not dict or not holdings:
        _fail("Column J", "Give each shareholder's holding periods.", "List every holder of stock.")
    need = []
    for who, periods in sorted(holdings.items()):
        if type(periods) is not list or not periods:
            _fail("Column J", f"{who} needs at least one holding period.", "Give from and to dates.")
        held = False
        for p in periods:
            if type(p) is not dict or set(p) != {"from", "to"}:
                _fail("Column J", f"Each holding period of {who} needs from and to.", "Use to null while still held.")
            start = _date("held from", p["from"])
            stop = None if p["to"] is None else _date("held to", p["to"])
            if stop is not None and stop < start:
                _fail("Column J", f"A holding period of {who} ends before it begins.", "Check the dates.")
            if f < e:
                held = held or (start <= f and (stop is None or stop >= f))
            else:
                held = held or (start <= f and (stop is None or stop >= e))
        if held:
            need.append(who)
    return {"must_consent": need, "rule": "shareholders on the filing date" if f < e else
            "shareholders and former shareholders from item E through the filing date"}


def _pct(part, whole):
    if whole <= 0:
        return None
    return (Decimal(part) / Decimal(whole) * 100).quantize(Decimal("0.01"), ROUND_HALF_UP)


def natural_business_year(monthly_gross_receipts, *, requested_year_end_month):
    """Rev. Proc. 2006-46 section 5.07 with the most recent 47 months, oldest first, as
    [{"month": "YYYY-MM", "amount"}]; the last month must be the requested year's last month."""
    rows = monthly_gross_receipts
    if type(rows) is not list or len(rows) < 47:
        _fail("Box P1", "The natural business year test needs 47 months of gross receipts (section 5.07(3)(c)).",
              "Give the most recent 47 months, oldest first.")
    rows = rows[-47:]
    months, amounts = [], []
    for r in rows:
        if type(r) is not dict or set(r) != {"month", "amount"}:
            _fail("Box P1", "Each month needs month (YYYY-MM) and amount.", "Give month and amount.")
        try:
            y, m = (int(x) for x in r["month"].split("-"))
            ym = date(y, m, 1)
        except Exception:
            _fail("Box P1", "A month must be written YYYY-MM.", "Correct the month.")
        if months and (ym.year * 12 + ym.month) != (months[-1].year * 12 + months[-1].month) + 1:
            _fail("Box P1", "The months must run one after another, oldest first.", "Give consecutive months.")
        a = money(str(r["amount"]))
        if a < 0:
            _fail("Box P1", "Gross receipts from sales and services can't be negative here.", "Check the amounts.")
        months.append(ym)
        amounts.append(a)
    if type(requested_year_end_month) is not int or not 1 <= requested_year_end_month <= 12 \
            or months[-1].month != requested_year_end_month:
        _fail("Box P1", "The 47 months must end with the last month of the requested tax year.",
              "End the list with the requested year's last month.")

    def test(end_index):
        pcts = []
        for k in range(3):
            stop = end_index - 12 * k
            window = amounts[stop - 11:stop + 1]
            pcts.append(_pct(sum(window[-2:], ZERO), sum(window, ZERO)))
        ok = all(p is not None and p >= 25 for p in pcts)
        avg = (sum(pcts) / 3).quantize(Decimal("0.01"), ROUND_HALF_UP) if all(p is not None for p in pcts) else None
        return pcts, ok, avg

    last = len(amounts) - 1
    pcts, ok, avg = test(last)
    others = []
    for shift in range(1, 12):
        p, o, a = test(last - shift)
        if o:
            others.append({"year_end_month": months[last - shift].month, "percentages": p, "average": a})
    better = [o for o in others if o["average"] > avg] if ok else []
    return {"percentages": pcts, "average": avg, "meets_25_percent_test": ok, "other_qualifying_year_ends": others,
            "natural_business_year": ok and not better}


def ownership_tax_year(shareholders):
    """Rev. Proc. 2006-46 section 5.08: {shareholder: {"shares", "tax_year_end_month", "disregarded_exempt"}}
    on the first day of the first effective year; the ownership tax year is a year end held by more than 50%."""
    if type(shareholders) is not dict or not shareholders:
        _fail("Box P2", "Give the shareholders' shares and tax year ends.", "List each shareholder.")
    total = ZERO
    by_end = {}
    for who, s in shareholders.items():
        if type(s) is not dict or set(s) != {"shares", "tax_year_end_month", "disregarded_exempt"} \
                or type(s["disregarded_exempt"]) is not bool or type(s["tax_year_end_month"]) is not int:
            _fail("Box P2", f"{who} needs shares, tax_year_end_month and disregarded_exempt.", "Give all three.")
        if s["disregarded_exempt"]:
            continue
        n = Decimal(str(s["shares"]))
        total += n
        by_end[s["tax_year_end_month"]] = by_end.get(s["tax_year_end_month"], ZERO) + n
    if total <= 0:
        _fail("Box P2", "Every shareholder is a disregarded tax-exempt shareholder; section 5.08 then counts them.",
              "Give disregarded_exempt false when the corporation is wholly owned by tax-exempt shareholders.")
    held = [m for m, n in by_end.items() if n * 2 > total]
    return {"ownership_tax_year_end_month": held[0] if held else None,
            "shares_by_year_end": {m: n for m, n in sorted(by_end.items())}}
