"""Mississippi corporate income and franchise tax, tax year 2025 (Form 83-105 set, Form 83-100 instructions).

Pinned source: references/state-local/US-MS/2025/2025 CIT INSTRUCTIONS 83-100 - Final 01.14.2026.pdf
(text via pdftotext -layout). Printed figures used:
  - Income tax: 0% on the first $5,000 of taxable income; 4% on the next $5,000; 5% on taxable
    income over $10,000.
  - Franchise tax: $0.75 per $1,000 (or fractional part) of capital in excess of $100,000, minimum tax $25.

Caller supplies the already-apportioned amounts. Mississippi taxable income adjustments, apportionment
factors, capital definition, Schedule and credit rules are NOT built here and must come from
the caller's computed records. Not verified from the printed text: whether the $25 minimum applies
when capital is above $100,000 only (applied here when any excess exists, zero otherwise).
Money is exact Decimal; results are rounded to cents with ROUND_HALF_UP.
"""
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
from .diagnostics import DiagnosticError, make

CENT = Decimal("0.01")
INCOME_BAND_1 = Decimal("5000")
INCOME_BAND_2 = Decimal("10000")
RATE_BAND_2 = Decimal("0.04")
RATE_BAND_3 = Decimal("0.05")
CAPITAL_EXEMPT = Decimal("100000")
FRANCHISE_PER_1000 = Decimal("0.75")
FRANCHISE_MINIMUM = Decimal("25")


class MSCorporateError(DiagnosticError):
    """Backward-compatible structured Mississippi corporate-tax refusal."""

    def __init__(self, message, *, line="input", fix="Correct the reviewed Mississippi corporate-tax input and recalculate."):
        super().__init__(make("blocker", "Mississippi Form 83-105", line, message, fix))


def _non_negative_decimal(value, label, line):
    if not isinstance(value, Decimal):
        raise MSCorporateError(f"{label} must be Decimal; floats are refused.",line=line,
            fix=f"Enter {label} as an exact Decimal value, not a float.")
    if value < 0:
        raise MSCorporateError(f"{label} cannot be negative.",line=line,
            fix=f"Enter zero or a positive reviewed amount for {label}.")
    return value


def corporate_income_tax_2025(taxable_income: Decimal) -> Decimal:
    income = _non_negative_decimal(taxable_income, "Mississippi taxable income", "83-105 taxable income")
    tax = Decimal("0")
    if income > INCOME_BAND_1:
        tax += (min(income, INCOME_BAND_2) - INCOME_BAND_1) * RATE_BAND_2
    if income > INCOME_BAND_2:
        tax += (income - INCOME_BAND_2) * RATE_BAND_3
    return tax.quantize(CENT, rounding=ROUND_HALF_UP)


def franchise_tax_2025(capital: Decimal) -> Decimal:
    value = _non_negative_decimal(capital, "Mississippi apportioned capital", "83-105 capital")
    excess = value - CAPITAL_EXEMPT
    if excess <= 0:
        return Decimal("0.00")
    thousands = (excess / Decimal("1000")).to_integral_value(rounding=ROUND_CEILING)
    tax = max(thousands * FRANCHISE_PER_1000, FRANCHISE_MINIMUM)
    return tax.quantize(CENT, rounding=ROUND_HALF_UP)
