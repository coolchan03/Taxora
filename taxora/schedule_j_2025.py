"""Schedule J (Form 1040) 2025, rough draft: farm income averaging, lines 1-23 line arithmetic.

Printed captions checked against f1040sj--2025.pdf. Caller supplies:
- line 1 taxable income, line 2a elected farm income (refused if above line 1),
- line 4 tax on line 3 at 2025 rates (table value from the Form 1040 tax computation),
- line 8, 12, 16 taxes at the 2022, 2023 and 2024 rates (not in references; caller-supplied),
- line 19, 20, 21 items the printed form lists but the draft does not compute (caller-supplied; default 0).

Line 5 is not on the printed form captions read here (the instructions define it); the draft takes it
from the caller as the amount that line 7 combines with line 6. Line 6 = line 2a / 3. Line 7 = line 5 + line 6,
not below zero. Line 9 = line 7 minus line 6 ... (the printed captions show line 10 = line 6 and line 11 =
line 9 + line 10); the draft takes line 9 from the caller. Line 13 and 14/15 rules for 2024 averaging are
caller-supplied. Line 23 = line 18 minus line 22 (tax to Form 1040).

Refused: elected farm income above taxable income; Schedule J left in 2024 years needs prior-year
inputs not in references. Rough draft; no OpenTaxSolver routine for Schedule J in the 2025 package.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money


class ScheduleJError(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise ScheduleJError(f"Schedule J {label}: {exc}") from None
    return v


def _cent(d):
    return d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def farm_averaging(*, line1, line2a="0.00", line4_tax_on_line3, line5="0.00", line8_tax_2022="0.00",
                   line9="0.00", line12_tax_2023="0.00", line13="0.00", line14="0.00",
                   line16_tax_2024="0.00", line19="0.00", line20="0.00", line21="0.00"):
    l1 = _amt(line1, "line 1")
    l2a = _amt(line2a, "line 2a")
    if l1 < 0 or l2a < 0:
        raise ScheduleJError("Schedule J lines 1 and 2a cannot be negative.")
    if l2a > l1:
        raise ScheduleJError("Schedule J line 2a cannot exceed line 1.")
    l3 = l1 - l2a
    l4 = _amt(line4_tax_on_line3, "line 4")
    l5 = _amt(line5, "line 5")
    l6 = _cent(l2a / Decimal("3"))
    l7 = max(Decimal("0"), l5 + l6)
    l8 = _amt(line8_tax_2022, "line 8")
    l10 = l6
    l11 = _amt(line9, "line 9") + l10
    l12 = _amt(line12_tax_2023, "line 12")
    l14 = l6
    l15 = _amt(line13, "line 13") + l14
    l16 = _amt(line16_tax_2024, "line 16")
    l17 = l4 + l8 + l12 + l16
    l18 = l17
    l22 = _amt(line19, "line 19") + _amt(line20, "line 20") + _amt(line21, "line 21")
    l23 = l18 - l22
    f = lambda d: f"{d:.2f}"
    return {"3": f(l3), "4": f(l4), "6": f(l6), "7": f(l7), "8": f(l8), "10": f(l10), "11": f(l11),
            "12": f(l12), "14": f(l14), "15": f(l15), "16": f(l16), "17": f(l17), "18": f(l18),
            "22": f(l22), "23": f(l23), "form1040_tax": f(l23),
            "schema": "taxora/schedule-j-draft/2025", "rough_draft": True, "can_file": False}
