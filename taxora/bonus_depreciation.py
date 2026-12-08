"""Special (bonus) depreciation allowance rates, tax year 2025 only.

Source: Instructions for Form 4562 (2025), "What's New" (https://www.irs.gov/instructions/i4562):
  * Property acquired and placed in service after January 19, 2025: 100% allowance (P.L. 119-21).
    A taxpayer may instead elect a 40% allowance (60% for long production period property and
    certain aircraft) for the first tax year ending after January 19, 2025.
  * Qualified property acquired before January 20, 2025 and placed in service in 2025: 40%
    (60% for long production period property and certain aircraft).

Election-out statement text: election_out_statement, from the printed 2025 Form 4562 instructions
(https://www.irs.gov/pub/irs-prior/i4562--2025.pdf, sha256 5c1c95b7...). Acquisition-date edge cases
beyond the before/after January 19/20, 2025 split are not implemented.
Only 2025 is pinned. Any other year raises.
"""
from decimal import Decimal, ROUND_HALF_UP
from datetime import date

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


def rate_for_date(tax_year: int, acquisition_date: date, *, long_production_or_aircraft: bool,
                  elect_transitional: bool = False) -> Decimal:
    """Return the 2025 allowance rate from the actual acquisition date.

    January 19, 2025 remains in the transitional period; January 20, 2025 is
    the first date eligible for the 100% rate unless the transitional election
    is made.
    """
    _year(tax_year)
    if not isinstance(acquisition_date, date) or isinstance(acquisition_date, type):
        raise ValueError("Acquisition date must be a date.")
    if acquisition_date.year != tax_year:
        raise ValueError("Acquisition date must be in the tax year.")
    return rate(tax_year, acquired_after_jan19_2025=acquisition_date > date(2025, 1, 19),
                long_production_or_aircraft=long_production_or_aircraft,
                elect_transitional=elect_transitional)


def allowance(tax_year: int, depreciable_basis, **kwargs) -> Decimal:
    """Special depreciation allowance in dollars and cents (rounded half-up)."""
    basis = money(depreciable_basis)
    if basis < 0:
        raise ValueError("Depreciable basis cannot be negative.")
    r = rate(tax_year, **kwargs)
    return (basis * r).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def election_out_statement(tax_year: int, property_class: str) -> str:
    """Statement text for the Form 4562 Part II line 14 election out (per class of property).

    Wording from the printed 2025 Instructions for Form 4562, "Election out" (sha256 5c1c95b7...),
    which requires the statement to name the class of property and say that no special
    depreciation allowance is claimed for that class.
    """
    _year(tax_year)
    if not isinstance(property_class, str) or not property_class.strip():
        raise ValueError("Name the class of property for the election out.")
    cls = property_class.strip()
    return (f"Election out under Form 4562 line 14 for class of property: {cls}. "
            f"For this class, you are not to claim any special depreciation allowance.")
