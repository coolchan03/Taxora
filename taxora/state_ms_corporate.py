"""Mississippi corporate income and franchise tax, tax year 2025 (Form 83-105 set, Form 83-100 instructions).

Pinned source: Mississippi Department of Revenue 2025 CIT Instructions 83-100
(official PDF SHA-256: 319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b). Printed figures used:
  - Income tax: 0% on the first $5,000 of taxable income; 4% on the next $5,000; 5% on taxable
    income over $10,000.
  - Franchise tax: $0.75 per $1,000 (or fractional part) of capital in excess of $100,000, minimum tax $25.

Caller supplies Mississippi taxable income and reviewed Form 83-110 lines 13/14/17. The assessed-
property floor, short-year proration, capital exemption, and line-18 thousand-dollar rounding are
calculated here. Capital definition, apportionment factors, schedules and credit rules still require
the caller's reviewed records. The 2025 instructions specify a $25 minimum franchise tax.
Money is exact Decimal; source form amounts are rounded to whole dollars and tax to cents.
"""
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
from .diagnostics import DiagnosticError, make

CENT = Decimal("0.01")
DOLLAR = Decimal("1")
INCOME_BAND_1 = Decimal("5000")
INCOME_BAND_2 = Decimal("10000")
RATE_BAND_2 = Decimal("0.04")
RATE_BAND_3 = Decimal("0.05")
CAPITAL_EXEMPT = Decimal("100000")
FRANCHISE_PER_1000 = Decimal("0.75")
FRANCHISE_MINIMUM = Decimal("25")
SOURCE_EVIDENCE = {
    "title": "2025 Mississippi Corporate Income and Franchise Tax Instructions (Form 83-100)",
    "url": "https://www.dor.ms.gov/sites/default/files/tax-forms/business/2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf",
    "sha256": "319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b",
}


class MSCorporateError(DiagnosticError):
    """Backward-compatible structured Mississippi corporate-tax refusal."""

    def __init__(self, message, *, line="input", fix="Correct the reviewed Mississippi corporate-tax input and recalculate."):
        super().__init__(make("blocker", "Mississippi Form 83-105", line, message, fix))


def _non_negative_decimal(value, label, line):
    if not isinstance(value, Decimal):
        raise MSCorporateError(f"{label} must be Decimal; floats are refused.",line=line,
            fix=f"Enter {label} as an exact Decimal value, not a float.")
    if not value.is_finite():
        raise MSCorporateError(f"{label} must be a finite amount.", line=line,
            fix=f"Enter a finite exact amount for {label}.")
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


def franchise_tax_2025(
    capital: Decimal,
    assessed_property_value: Decimal | None = None,
    *,
    months: int = 12,
    initial_return: bool = False,
    capital_exemption: Decimal = Decimal("0"),
) -> Decimal:
    """Compute 2025 Form 83-110 lines 15-18 and Form 83-105 line 2.

    ``capital`` is reviewed Form 83-110 line 13; assessed property is line 14.
    ``None`` is refused to prevent silently omitting the statutory property floor.
    """
    value = _non_negative_decimal(capital, "Mississippi apportioned capital", "83-110 line 13")
    if assessed_property_value is None:
        raise MSCorporateError("Reviewed assessed value of Mississippi property is required.",
            line="83-110 assessed property",
            fix="Enter the reviewed Form 83-110 line 14 amount, including all required Mississippi property.")
    assessed = _non_negative_decimal(assessed_property_value,
        "Mississippi assessed property value", "83-110 line 14")
    exemption = _non_negative_decimal(capital_exemption,
        "Mississippi capital exemption", "83-110 line 17")
    if isinstance(months, bool) or not isinstance(months, int) or not 1 <= months <= 12:
        raise MSCorporateError("Return period must be a whole number of months from 1 through 12.",
            line="83-110 line 16", fix="Enter the reviewed return period in whole months.")
    if not isinstance(initial_return, bool):
        raise MSCorporateError("Initial-return indicator must be true or false.",
            line="83-110 line 16", fix="Set initial_return to a JSON boolean.")

    # The instructions require dollar rounding; Form 83-110 rounds the resulting
    # taxable capital up to the next $1,000 before it flows to Form 83-105.
    line15 = max(value, assessed).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    line16 = line15 if initial_return or months == 12 else (line15 * Decimal(months) / Decimal(12)).quantize(
        DOLLAR, rounding=ROUND_HALF_UP
    )
    taxable_capital = max(Decimal("0"), line16 - exemption)
    rounded_capital = (taxable_capital / Decimal("1000")).to_integral_value(
        rounding=ROUND_CEILING
    ) * Decimal("1000")
    excess = rounded_capital - CAPITAL_EXEMPT
    thousands = (max(excess, Decimal("0")) / Decimal("1000")).to_integral_value(rounding=ROUND_CEILING)
    tax = max(thousands * FRANCHISE_PER_1000, FRANCHISE_MINIMUM)
    return tax.quantize(CENT, rounding=ROUND_HALF_UP)
