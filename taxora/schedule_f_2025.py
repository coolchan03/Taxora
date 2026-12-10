"""Schedule F (Form 1040) 2025, rough draft: farm income and expenses, Parts I-III.

Printed captions checked against f1040sf--2025.pdf. Caller supplies each line amount.
- Part I: line 9 = lines 1c, 2, 3b, 4b, 5a, 5c, 6b, 6d, 7, 8 plus Part III line 50 (the printed
  Part III instruction says line 50 goes to Part I line 9). Line 34 = line 9 minus line 33.
- Part II: line 33 = lines 10-32f (caller supplies each expense; line 32 is a list 32a-32f).
- Part III: line 44 = lines 37, 38b, 39b, 40a, 40c, 41, 42, 43; line 49 = line 47 minus line 48;
  line 47 = lines 45 and 46; line 50 = line 44 minus line 49.
Defaults (rough draft):
- Line 1a and 1b (purchased resale items) are not summed into line 9; caller supplies 1c net.
- Line 34 negative (a loss) is returned with loss_flag True; at-risk and passive limits (Form 6198,
  Form 8582) are not applied here.
- Line 36 investment-at-risk box is caller text only; not computed.
Schedule 1 line 6 receives the net farm profit or loss. Rough draft; no OpenTaxSolver farm routine in
the 2025 package, so no cross-check.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

INCOME_9 = ("1c", "2", "3b", "4b", "5a", "5c", "6b", "6d", "7", "8")
EXPENSE_LINES = ("10", "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21a", "21b",
                 "22", "23", "24a", "24b", "25", "26", "27", "28", "29", "30", "31", "32a", "32b",
                 "32c", "32f")
PART3_44 = ("37", "38b", "39b", "40a", "40c", "41", "42", "43")


class ScheduleFError(ValueError):
    pass


def _amt(raw, label, allow_negative=False):
    try:
        v = money(raw)
    except ValueError as exc:
        raise ScheduleFError(f"Schedule F {label}: {exc}") from None
    if not allow_negative and v < 0:
        raise ScheduleFError(f"Schedule F {label} cannot be negative.")
    return v


def _take(lines, allowed, label):
    bad = set(lines) - set(allowed)
    if bad:
        raise ScheduleFError(f"Unknown Schedule F {label} line(s): {sorted(bad)}.")
    return {k: _amt(lines.get(k, "0"), f"line {k}") for k in allowed}


def _f(d):
    return f"{d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"


def farm_income(*, part1=None, expenses=None, part3=None, line45="0.00", line46="0.00", line48="0.00"):
    p1 = _take(part1 or {}, INCOME_9, "Part I")
    ex = _take(expenses or {}, EXPENSE_LINES, "Part II")
    p3 = _take(part3 or {}, PART3_44, "Part III")
    l45 = _amt(line45, "line 45")
    l46 = _amt(line46, "line 46")
    l48 = _amt(line48, "line 48")
    l44 = sum(p3.values(), Decimal("0"))
    l47 = l45 + l46
    l49 = l47 - l48
    if l49 < 0:
        raise ScheduleFError("Schedule F line 49 (cost sold) cannot be negative.")
    l50 = l44 - l49
    l9 = sum(p1.values(), Decimal("0")) + l50
    l33 = sum(ex.values(), Decimal("0"))
    l34 = l9 - l33
    return {"9": _f(l9), "33": _f(l33), "34": _f(l34), "44": _f(l44), "47": _f(l47), "49": _f(l49),
            "50": _f(l50), "schedule1_line6": _f(l34), "loss_flag": l34 < 0,
            "schema": "taxora/schedule-f-draft/2025", "rough_draft": True, "can_file": False}
