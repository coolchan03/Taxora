"""Form 8697 (Rev. December 2025) Part II, Simplified Marginal Impact Method (SMIM), for a pass-through entity
that applies the look-back method at the entity level (a partnership that isn't closely held), and its
amount on Form 1065 page 1 line 24.

Sources: Form 8697 (Rev. 12-2025), https://www.irs.gov/pub/irs-pdf/f8697.pdf, and its instructions (Rev.
12-2025), https://www.irs.gov/pub/irs-pdf/i8697.pdf (both read 2026-12-24):
  - line 2 = line 1 x the applicable regular tax rate: for tax years beginning in 2018 or later, 37% for a
    pass-through entity in which more than 50% of the interests are held by individuals directly or
    through other pass-through entities at all times during the year, otherwise 21%;
  - line 4 = line 3 x the applicable AMT rate: 28% (individual-held, years from 1993) or 0% (others, years
    beginning after 2017);
  - line 5: the larger of lines 2 and 4; when both are negative, the one larger in absolute value; when
    one is negative and the other positive, the positive one;
  - "Pass-through entities: Skip line 6 and enter on line 7 the amount from line 5";
  - lines 8 and 9: interest at the overpayment rate under section 6621, compounded daily, from the due date
    (no extensions) of the prior year's return to the due date (no extensions) of the filing year's return
    (or, if earlier, the date that return is filed and the tax paid); for contracts completed after August
    5, 1997, each interest accrual period runs from the day after a return due date to the next year's
    return due date, at the overpayment rate in effect on its first day;
  - line 11 (net interest owed) goes on Form 1065 page 1 line 24 (2025 i1065, line 24); a net refund
    (line 10a) is filed separately and not attached.
Only tax years beginning in 2018 or later are figured here; earlier years' rates are refused. Each accrual
period (its end, the next return due date, and its rate from the instructions' Table 1, non-corporate) is
entered; the periods must run back to back from the prior year's due date to the filing year's.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP

from taxora.individual_payroll import guided
from taxora.irs_interest import _year_days, factor
from taxora.money import money
from taxora.source_registry import require_verified

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
YEAR = {"year_ended", "return_due_date", "line1", "line3", "accrual_periods"}


def _fail(line, message, fix):
    raise guided("Form 8697", line, message, fix)


def _date(v, label):
    try:
        return datetime.date.fromisoformat(v)
    except (TypeError, ValueError):
        _fail(label, f"{label} must be a date as YYYY-MM-DD.", f"Enter {label}.")


def _line5(l2, l4):
    if l2 < 0 and l4 < 0:
        return l2 if abs(l2) >= abs(l4) else l4
    if (l2 < 0) != (l4 < 0):
        return l2 if l2 >= 0 else l4
    return max(l2, l4)


def _interest(amount, start, end, periods, label):
    """Daily compounding from start (the prior year's return due date) to end (the filing year's), over the
    entered accrual periods: [{"through": the next return due date, "rate": the overpayment rate in effect on
    the period's first day}], consecutive, the last one ending on end."""
    if type(periods) is not list or not periods:
        _fail(label, f"{label} needs its accrual periods (through, rate).", "Give the accrual periods in order.")
    total, cur, rows = abs(amount), start, []
    for p in periods:
        if type(p) is not dict or set(p) != {"through", "rate"}:
            _fail(label, "Each accrual period needs through and rate.", "Give through and rate.")
        through = _date(p["through"], f"{label} accrual period end")
        if not cur < through <= cur.replace(year=cur.year + 1) + datetime.timedelta(days=3):
            _fail(label, "Each accrual period runs from the day after one return due date to the next (about a "
                  "year).", "Give consecutive accrual periods ending on each year's return due date.")
        try:
            r = Decimal(str(p["rate"]))
        except Exception:
            r = Decimal("-1")
        if not Decimal("0") < r < Decimal("100"):
            _fail(label, "Each accrual rate is the overpayment rate as a percent, such as 7.", "Enter the Table 1 rate.")
        grown, day = total, cur
        while day < through:   # the days after `day` through `stop`, split at December 31 for the day count
            dec31 = datetime.date(day.year, 12, 31)
            stop = min(through, dec31 if day < dec31 else datetime.date(day.year + 1, 12, 31))
            grown = grown * (1 + factor(str(r), (stop - day).days, _year_days(stop.year)))
            day = stop
        rows.append({"from": (cur + datetime.timedelta(days=1)).isoformat(), "through": through.isoformat(),
                     "rate": r, "interest": (grown - total).quantize(CENT, ROUND_HALF_UP)})
        total, cur = grown, through
    if cur != end:
        _fail(label, f"The last accrual period must end on the filing year's return due date ({end.isoformat()}).",
              "Add or correct the accrual periods.")
    return (total - abs(amount)).quantize(CENT, ROUND_HALF_UP), rows


def part2(*, years, held_by_individuals, filing_year_due_date):
    require_verified("f8697", 2025)
    require_verified("i8697", 2025)
    if type(held_by_individuals) is not bool:
        _fail("2", "held_by_individuals (more than 50% held by individuals all year) is true or false.", "Answer it.")
    if type(years) is not list or not 1 <= len(years) <= 3:
        _fail("1", "Part II takes one to three prior years (attach more Forms 8697 for more).", "Give 1 to 3 years.")
    end = _date(filing_year_due_date, "filing year return due date")
    regular, amt = (Decimal("0.37"), Decimal("0.28")) if held_by_individuals else (Decimal("0.21"), Decimal("0"))
    cols = []
    for i, y in enumerate(years):
        if type(y) is not dict or set(y) != YEAR:
            _fail("1", "Each year needs " + ", ".join(sorted(YEAR)) + ".", "Give each prior year those keys.")
        ended = _date(y["year_ended"], "year ended")
        if ended < datetime.date(2018, 12, 31):
            _fail("2", "Only tax years beginning in 2018 or later are figured here.", "Use the earlier rates by hand.")
        due = _date(y["return_due_date"], "prior year return due date")
        if due >= end:
            _fail("8", "The prior year's return due date must be before the filing year's.", "Check the dates.")
        l1, l3 = money(str(y["line1"])), money(str(y["line3"]))
        l2 = (l1 * regular).quantize(CENT, ROUND_HALF_UP)
        l4 = (l3 * amt).quantize(CENT, ROUND_HALF_UP)
        l5 = _line5(l2, l4)
        l7 = l5
        interest, rows = _interest(l7, due, end, y["accrual_periods"], f"column {'abc'[i]}") if l7 else (ZERO, [])
        cols.append({"year_ended": ended.isoformat(), "1": l1, "2": l2, "3": l3, "4": l4, "5": l5, "7": l7,
                     "8": interest if l7 > 0 else ZERO, "9": interest if l7 < 0 else ZERO, "accrual": rows})
    l8 = sum((c["8"] for c in cols), ZERO)
    l9 = sum((c["9"] for c in cols), ZERO)
    return {"columns": cols, "8d": l8, "9d": l9, "10a": max(l9 - l8, ZERO), "11": max(l8 - l9, ZERO),
            "rates": {"regular": regular, "amt": amt},
            "source": "Form 8697 (Rev. 12-2025) Part II; Instructions for Form 8697 (Rev. 12-2025)"}
