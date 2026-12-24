"""Form 8866 (Rev. December 2025), look-back interest for property depreciated under the income forecast
method, for a pass-through entity that isn't closely held, and its amount on Form 1065 page 1 line 25.

Sources: Form 8866 (Rev. 12-2025), https://www.irs.gov/pub/irs-pdf/f8866.pdf, and its instructions (Rev.
12-2025), https://www.irs.gov/pub/irs-pdf/i8866.pdf (both read 2026-12-24):
  - "Pass-through entities: Skip lines 1, 3, 4, and 5";
  - line 6 for a pass-through entity = line 2 x the applicable regular tax rate: for tax years beginning in
    2018 or later, 37% when more than 50% of the interests are held by individuals directly or through other
    pass-through entities at all times during the year, otherwise 21%;
  - lines 7 and 8: interest compounded daily at the applicable rate from the due date (no extensions) of the
    prior year's return to the due date (no extensions) of the recomputation year's return; line 10 (net
    interest owed) goes on Form 1065 page 1 line 25 (2025 i1065, line 25); a net refund (line 9a) is filed
    separately.
Two prior-year columns, (a) and (b), with column (c) the total. The accrual periods and their overpayment
rates are entered as for Form 8697 (`taxora/form8697_smim.py`). Tax years beginning before 2018 are refused.
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP

from taxora.form8697_smim import _date, _interest
from taxora.individual_payroll import guided
from taxora.money import money
from taxora.source_registry import require_verified

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
YEAR = {"year_ended", "return_due_date", "line2", "accrual_periods"}


def _fail(line, message, fix):
    raise guided("Form 8866", line, message, fix)


def passthrough(*, years, held_by_individuals, recomputation_year_due_date):
    require_verified("f8866", 2025)
    require_verified("i8866", 2025)
    if type(held_by_individuals) is not bool:
        _fail("6", "held_by_individuals (more than 50% held by individuals all year) is true or false.", "Answer it.")
    if type(years) is not list or not 1 <= len(years) <= 2:
        _fail("2", "Form 8866 takes one or two prior years (columns (a) and (b)).", "Give 1 or 2 years.")
    end = _date(recomputation_year_due_date, "recomputation year return due date")
    rate = Decimal("0.37") if held_by_individuals else Decimal("0.21")
    cols = []
    for i, y in enumerate(years):
        if type(y) is not dict or set(y) != YEAR:
            _fail("2", "Each year needs " + ", ".join(sorted(YEAR)) + ".", "Give each prior year those keys.")
        if _date(y["year_ended"], "year ended") < datetime.date(2018, 12, 31):
            _fail("6", "Only tax years beginning in 2018 or later are figured here.", "Use the earlier rates by hand.")
        due = _date(y["return_due_date"], "prior year return due date")
        if due >= end:
            _fail("7", "The prior year's return due date must be before the recomputation year's.", "Check the dates.")
        l2 = money(str(y["line2"]))
        l6 = (l2 * rate).quantize(CENT, ROUND_HALF_UP)
        interest, rows = _interest(l6, due, end, y["accrual_periods"], f"column {'ab'[i]}") if l6 else (ZERO, [])
        cols.append({"year_ended": y["year_ended"], "2": l2, "6": l6, "7": interest if l6 > 0 else ZERO,
                     "8": interest if l6 < 0 else ZERO, "accrual": rows})
    l7 = sum((c["7"] for c in cols), ZERO)
    l8 = sum((c["8"] for c in cols), ZERO)
    return {"columns": cols, "7c": l7, "8c": l8, "9a": max(l8 - l7, ZERO), "10": max(l7 - l8, ZERO),
            "rate": rate, "source": "Form 8866 (Rev. 12-2025); Instructions for Form 8866 (Rev. 12-2025)"}
