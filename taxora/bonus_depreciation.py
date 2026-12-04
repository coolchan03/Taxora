"""Special (bonus) depreciation allowance rates, tax year 2025 only.

Source: Instructions for Form 4562 (2025), "What's New" (https://www.irs.gov/instructions/i4562):
  * Property acquired and placed in service after January 19, 2025: 100% allowance (P.L. 119-21).
    A taxpayer may instead elect a 40% allowance (60% for long production period property and
    certain aircraft) for the first tax year ending after January 19, 2025.
  * Qualified property acquired before January 20, 2025 and placed in service in 2025: 40%
    (60% for long production period property and certain aircraft).

NOT implemented here (text not verified from the official instructions Part II, Line 14):
  the election-out statement mechanics and any acquisition-date edge cases beyond the
  before/after January 19/20, 2025 split.
Only 2025 is pinned. Any other year raises.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

TAX_YEAR = 2025
SOURCE = "irs-4562-instructions-2025"
RATE_100 = Decimal("1.00")
RATE_60 = Decimal("0.60")
RATE_40 = Decimal("0.40")


def _year(tax_year: int) -> None:
    if tax_year != TAX_YEAR:
        raise ValueError(f"Bonus depreciation rates are pinned for {TAX_YEAR} only; not {tax_year}.")


def rate(tax_year: int, *, acquired_after_jan19_2025: bool, long_production_or_aircraft: bool,
         elect_transitional: bool = False) -> Decimal:
    """Special depreciation allowance rate for property placed in service in 2025."""
    _year(tax_year)
    if not isinstance(acquired_after_jan19_2025, bool) or not isinstance(long_production_or_aircraft, bool):
        raise ValueError("Acquisition date and property class flags must be booleans.")
    if acquired_after_jan19_2025 and not elect_transitional:
        return RATE_100
    return RATE_60 if long_production_or_aircraft else RATE_40


def allowance(tax_year: int, depreciable_basis, **kwargs) -> Decimal:
    """Special depreciation allowance in dollars and cents (rounded half-up)."""
    basis = money(depreciable_basis)
    if basis < 0:
        raise ValueError("Depreciable basis cannot be negative.")
    r = rate(tax_year, **kwargs)
    return (basis * r).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
