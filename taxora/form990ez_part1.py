"""Form 990-EZ Part I revenue, expenses and net assets arithmetic (2025). Draft.

Source (read-only): references/federal/irs/2025/f990ez--2025.pdf, Part I (Rev. 2025):
  5c = 5a - 5b; 6d = 6a + 6b - 6c; 7c = 7a - 7b;
  9 = lines 1 + 2 + 3 + 4 + 5c + 6d + 7c + 8; 17 = lines 10 through 16;
  18 = 9 - 17; 21 = 18 + 19 + 20 (net assets at end of year).
Part II balance sheet, Part III and schedules are not built. Eligibility for Form 990-EZ
(gross receipts and total assets thresholds) is in taxora/form990_eligibility.py (i990 rules).
Blank required inputs are refused. Exact Decimal money.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

FORM = "Form 990-EZ"
REVENUE_KEYS = ("1", "2", "3", "4", "8")
EXPENSE_KEYS = ("10", "11", "12", "13", "14", "15", "16")


def _req(key, inputs):
    if key not in inputs or inputs[key] is None:
        raise refuse(FORM, 'see message', f"Missing {FORM} line {key}; enter 0 if none.", f"Missing {FORM} line {key}; enter 0 if none.")
    return money(str(inputs[key]))


def part1(inputs: dict) -> dict:
    l5c = _req("5a", inputs) - _req("5b", inputs)
    l6d = _req("6a", inputs) + _req("6b", inputs) - _req("6c", inputs)
    l7c = _req("7a", inputs) - _req("7b", inputs)
    revenue_sum = sum((_req(k, inputs) for k in REVENUE_KEYS), Decimal("0.00"))
    l9 = revenue_sum + l5c + l6d + l7c
    l17 = sum((_req(k, inputs) for k in EXPENSE_KEYS), Decimal("0.00"))
    l18 = l9 - l17
    l21 = l18 + _req("19", inputs) + _req("20", inputs)
    return {"5c": l5c, "6d": l6d, "7c": l7c, "9": l9, "17": l17, "18": l18, "21": l21}


def part2_balance(inputs: dict) -> dict:
    """Form 990-EZ Part II (balance sheet, end-of-year column B). Source: f990ez--2025.pdf.

    25 = 22 + 23 + 24 (total assets); 27 = 25 - 26 (net assets). Line 27 must agree with Part I
    line 21 (checked by tie_part2_to_part1). Beginning-of-year column is not built here.
    """
    l25 = _req("22", inputs) + _req("23", inputs) + _req("24", inputs)
    l27 = l25 - _req("26", inputs)
    return {"25": l25, "27": l27}


def tie_part2_to_part1(line27_part2, line21_part1) -> list:
    """Return [] when Part II line 27 equals Part I line 21, else one blocker-style message."""
    a = money(str(line27_part2))
    b = money(str(line21_part1))
    if a == b:
        return []
    return [f"Form 990-EZ Part II line 27 {a} does not equal Part I line 21 {b}."]
