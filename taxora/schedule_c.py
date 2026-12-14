"""Schedule C (Form 1040), 2025: profit or loss from business, Parts I, II, III (COGS total), V.

Line numbers are from the printed 2025 Schedule C
(https://www.irs.gov/pub/irs-prior/f1040sc--2025.pdf, sha256 ddf401dbe060467d39f90ad2abf645df1de31512821a150dc68a3882bbf19716).
Cost of goods sold (line 4) is an input equal to Part III line 42. Part IV vehicle and Form 8829
home-office are required inputs; their detail is not computed here.
Review-only.
"""
from decimal import Decimal
from taxora.money import money

EXPENSE_LINES = ("8","9","10","11","12","13","14","15","16a","16b","17","18","19","20a","20b",
                 "21","22","23","24a","24b","25","26")


class ScheduleCError(ValueError):
    pass


def _amt(v, label, signed=False):
    try:
        x = money(v)
    except ValueError as exc:
        raise ScheduleCError(f"{label}: {exc}") from None
    if not signed and x < 0:
        raise ScheduleCError(f"{label} cannot be negative.")
    return x


def _cogs_part3(p):
    """Part III lines 35 to 42: line 40 is 35 through 39, line 42 is 40 less 41."""
    keys = ("line35", "line36", "line37", "line38", "line39")
    total = sum((_amt(p.get(k, "0"), f"Part III {k}") for k in keys), Decimal("0"))
    ending = _amt(p.get("line41", "0"), "Part III line 41")
    return total - ending


def schedule_c(*, gross_receipts, returns, other_income, cogs, expenses,
               line27a, other_expenses, home_office, vehicle=None, form8829=False, part3=None) -> dict:
    line1 = _amt(gross_receipts, "line 1")
    line2 = _amt(returns, "line 2")
    if line2 > line1:
        raise ScheduleCError("Line 2 returns cannot exceed line 1 gross receipts.")
    line3 = line1 - line2
    if part3 is not None:
        if cogs is not None:
            raise ScheduleCError("Enter cost of goods sold either as line 4 or as Part III, not both.")
        cogs_v = _cogs_part3(part3)
    else:
        cogs_v = _amt(cogs, "line 4 cost of goods sold")
    line4 = cogs_v
    line5 = line3 - line4
    line6 = _amt(other_income, "line 6 other income")
    line7 = line5 + line6
    for k in expenses:
        if k not in EXPENSE_LINES:
            raise ScheduleCError(f"Unknown Schedule C expense line {k!r}.")
    exp_total = sum((_amt(expenses.get(k, "0"), f"line {k}") for k in EXPENSE_LINES), Decimal("0"))
    line27a_v = _amt(line27a, "line 27a")
    line27b = sum((_amt(v, f"Part V {name}") for name, v in other_expenses), Decimal("0"))
    line28 = exp_total + line27a_v + line27b
    line29 = line7 - line28
    line30 = _amt(home_office, "line 30 home office")
    if _amt(expenses.get("9", "0"), "line 9") > 0 and not vehicle:
        raise ScheduleCError("Line 9 car and truck expenses require Part IV vehicle information.")
    if vehicle is not None:
        for key in ("line43", "miles_business", "miles_total", "evidence", "other_vehicle", "available_off_duty"):
            if key not in vehicle:
                raise ScheduleCError(f"Part IV {key} is required.")
    if line30 > 0 and not form8829:
        raise ScheduleCError("Line 30 home office expenses require Form 8829 attached.")
    line31 = line29 - line30
    f = lambda d: f"{d:.2f}"
    return {"line3": f(line3), "line4": f(line4), "line5": f(line5), "line7": f(line7), "line27b": f(line27b),
            "line28": f(line28), "line29": f(line29), "line31": f(line31)}
