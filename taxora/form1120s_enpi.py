"""Form 1120-S line 23a Part A: excess net passive income tax (2025 worksheet).

Sources (read-only, references/federal/irs/2025):
  - i1120s--2025.pdf, Instructions for Form 1120-S (2025), "Line 23a" and the worksheet "Excess Net
    Passive Income Tax Worksheet for Line 23a" (worksheet lines 1-11, 21% rate on line 11).
    SHA-256: eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2.
Scope: worksheet lines 1-11 only. Line 9 (taxable income) is a caller input: the instructions say it is
Form 1120 lines 1-28 computed for the corporation. The reduction of passive income passed through to
shareholders under section 1366(f)(3) is NOT drafted. LIFO recapture (line 23a) and Form 4255 (line 23c)
are NOT drafted here.
Rule from the worksheet: if line 2 is not greater than line 3, no tax; if taxable income is not positive,
no tax (the instructions say the tax applies only if the corporation has taxable income).
"""

from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import arithmetic_context, money
from .diagnostics import refuse

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _amt(label, value) -> Decimal:
    if value is None:
        raise refuse('Form 1120S', 'n/a', f"Missing Excess Net Passive Income worksheet input: {label}.", f"Missing Excess Net Passive Income worksheet input: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    return money(value)


def enpi_tax(*, gross_receipts, passive_investment_income, directly_connected_deductions,
             taxable_income) -> dict:
    """Worksheet lines 1-11. Returns each line and the tax (line 11) rounded to cents."""
    with localcontext(arithmetic_context()):
        return _enpi_tax(gross_receipts=gross_receipts,
                         passive_investment_income=passive_investment_income,
                         directly_connected_deductions=directly_connected_deductions,
                         taxable_income=taxable_income)


def _enpi_tax(*, gross_receipts, passive_investment_income, directly_connected_deductions,
              taxable_income) -> dict:
    l1 = _amt("line 1 gross receipts", gross_receipts)
    l2 = _amt("line 2 passive investment income", passive_investment_income)
    l5 = _amt("line 5 deductions connected with line 2 income", directly_connected_deductions)
    l9 = _amt("line 9 taxable income", taxable_income)
    if l1 < 0 or l2 < 0 or l5 < 0 or l9 < 0:
        raise refuse('Form 1120S', 'n/a', "Gross receipts, passive income, deductions and taxable income must be zero or positive.", "Gross receipts, passive income, deductions and taxable income must be zero or positive.")
    l3 = l1 * Decimal("0.25")
    if l2 <= l3:
        return {"3": l3, "4": ZERO, "6": ZERO, "7": ZERO, "8": ZERO, "9": l9, "10": ZERO, "11": ZERO}
    l4 = l2 - l3
    l6 = l2 - l5
    l7 = l4 / l2  # Retain the exact ratio until line 8; do not round the worksheet percentage.
    l8 = l6 * l7
    if l9 <= 0:
        l10 = ZERO
    else:
        l10 = min(l8, l9)
    l11 = (l10 * Decimal("0.21")).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"3": l3, "4": l4, "6": l6, "7": l7, "8": l8, "9": l9, "10": l10, "11": l11}
