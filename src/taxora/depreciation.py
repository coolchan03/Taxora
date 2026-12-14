"""Separate book and tax depreciation for fixed assets.

This module holds the *mechanics* only: declining-balance with a switch to
straight line, the averaging conventions, rounding, disposal-year handling
and the book/tax difference. It holds no rule choices. The recovery period,
method factor and convention for an asset come from the year package and
the preparer as data, each with a citation, and Section 179 or special
depreciation amounts are inputs the preparer supplies with their own
support; this module never decides eligibility.

Rates are worked out with exact fractions and rounded year by year the way
the published IRS tables (Pub. 946, Appendix A) are, so they reproduce those
tables and always sum to 100%. Dollar amounts are rounded on a cumulative
basis, so an asset's depreciation sums to its basis to the cent.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from fractions import Fraction

from .diagnostics import Diagnostic, Severity
from .integrations.aera import TaxAdjustment
from .money import Money

__all__ = ["Convention", "TaxMethod", "BookMethod", "DepreciableAsset", "DepreciationRow",
           "rate_schedule", "tax_depreciation", "book_depreciation", "schedule", "check_asset",
           "difference_adjustment", "DepreciationError"]

PCT_PLACES = Decimal("0.0001")  # 0.01% expressed as a fraction of 1
CENT = Decimal("0.01")


class DepreciationError(ValueError):
    pass


class Convention(str, Enum):
    FULL_YEAR = "full_year"
    HALF_YEAR = "half_year"
    MID_QUARTER = "mid_quarter"
    MID_MONTH = "mid_month"


def _quarter(d: date) -> int:
    return (d.month - 1) // 3 + 1


def first_year_fraction(convention: Convention, placed: date) -> Fraction:
    if convention is Convention.FULL_YEAR:
        return Fraction(1)
    if convention is Convention.HALF_YEAR:
        return Fraction(1, 2)
    if convention is Convention.MID_QUARTER:
        return (Fraction(4 - _quarter(placed)) + Fraction(1, 2)) / 4
    return (Fraction(12 - placed.month) + Fraction(1, 2)) / 12


def disposal_year_fraction(convention: Convention, disposed: date) -> Fraction:
    if convention is Convention.FULL_YEAR:
        return Fraction(0)
    if convention is Convention.HALF_YEAR:
        return Fraction(1, 2)
    if convention is Convention.MID_QUARTER:
        return (Fraction(_quarter(disposed)) - Fraction(1, 2)) / 4
    return (Fraction(disposed.month) - Fraction(1, 2)) / 12


def _to_fraction(value: Decimal | int | str) -> Fraction:
    if isinstance(value, float):
        raise DepreciationError("use Decimal, int or str, never float")
    return Fraction(Decimal(value))


def rate_schedule(recovery_years: Decimal | int | str, factor: Decimal | int | str, convention: Convention,
                  placed: date, places: Decimal = PCT_PLACES) -> list[Decimal]:
    """Yearly rates (fractions of basis) for declining balance at ``factor``
    (2 = 200%, 1.5 = 150%, 1 = straight line), switching to straight line in
    the first year it gives more, with the first-year ``convention``.

    Each year's rate is rounded to ``places`` and the next year works from
    the rounded remainder, which is how the published tables are built, so
    the rates always sum to exactly 1. Real property tables use 0.001%
    (``places=Decimal("0.00001")``)."""
    life = _to_fraction(recovery_years)
    fac = _to_fraction(factor)
    if life <= 0 or fac < 1:
        raise DepreciationError("recovery period must be positive and the factor at least 1")
    remaining, remaining_life = Decimal(1), life
    out: list[Decimal] = []
    first = True
    while remaining > 0:
        t = first_year_fraction(convention, placed) if first else min(Fraction(1), remaining_life)
        first = False
        if remaining_life <= t:
            dep = remaining
        else:
            rem = Fraction(remaining)
            exact = max(rem * t / remaining_life, rem * fac / life * t)
            dep = min(remaining, (Decimal(exact.numerator) / Decimal(exact.denominator)).quantize(places, ROUND_HALF_UP))
        out.append(dep)
        remaining -= dep
        remaining_life -= t
        if len(out) > 200:
            raise DepreciationError("schedule did not converge")
    return out


@dataclass(frozen=True)
class TaxMethod:
    recovery_years: Decimal
    factor: Decimal
    convention: Convention
    citation: str
    sec179: Money = Money(0)
    special_allowance: Money = Money(0)

    def __post_init__(self) -> None:
        if not self.citation.strip():
            raise DepreciationError("a tax depreciation method needs a citation")


@dataclass(frozen=True)
class BookMethod:
    """Straight line by month. The placed-in-service month counts in full;
    the disposal month does not."""

    useful_life_months: int
    salvage: Money = Money(0)

    def __post_init__(self) -> None:
        if self.useful_life_months <= 0:
            raise DepreciationError("useful life must be at least one month")


@dataclass(frozen=True)
class DepreciableAsset:
    asset_id: str
    description: str
    cost: Money
    placed_in_service: date
    tax: TaxMethod
    book: BookMethod
    business_use_percent: Decimal = Decimal(100)
    depreciable: bool = True
    disposed: date | None = None
    listed_property: bool = False

    def tax_basis(self) -> Money:
        business = (self.cost * (self.business_use_percent / 100)).round_cents()
        return business - self.tax.sec179 - self.tax.special_allowance


def check_asset(asset: DepreciableAsset) -> list[Diagnostic]:
    t = f"assets/{asset.asset_id}"
    d: list[Diagnostic] = []
    if not Decimal(0) <= asset.business_use_percent <= Decimal(100):
        d.append(Diagnostic("DEPR_BUSINESS_USE", Severity.CRITICAL, "Business use must be 0-100%.", t))
    if asset.tax_basis() < Money(0):
        d.append(Diagnostic("DEPR_BASIS_NEGATIVE", Severity.CRITICAL,
                            "Section 179 and special depreciation exceed the business basis.", t))
    if asset.disposed and asset.disposed < asset.placed_in_service:
        d.append(Diagnostic("DEPR_DATES", Severity.CRITICAL, "Disposed before placed in service.", t))
    if asset.listed_property and asset.business_use_percent <= 50:
        d.append(Diagnostic("DEPR_LISTED_LOW_USE", Severity.WARNING,
                            "Listed property at 50% business use or less: confirm the method the rules require.", t,
                            citation="IRC §280F(b)"))
    if asset.book.salvage > asset.cost:
        d.append(Diagnostic("DEPR_SALVAGE", Severity.ERROR, "Book salvage value exceeds cost.", t))
    return d


def _cumulative_cents(total: Money, rates: list[Decimal]) -> list[Money]:
    out, cum_rate, cum_amount = [], Decimal(0), Money(0, total.currency)
    for r in rates:
        cum_rate += r
        target = (total * cum_rate).round_cents()
        out.append(target - cum_amount)
        cum_amount = target
    return out


def _full_tax_schedule(asset: DepreciableAsset) -> list[Money]:
    m = asset.tax
    rates = rate_schedule(m.recovery_years, m.factor, m.convention, asset.placed_in_service)
    return _cumulative_cents(asset.tax_basis(), rates)


def tax_depreciation(asset: DepreciableAsset, year: int) -> Money:
    """Regular depreciation for ``year`` plus any Section 179 and special
    allowance in the placed-in-service year."""
    zero = Money(0, asset.cost.currency)
    pis = asset.placed_in_service.year
    if not asset.depreciable or year < pis or check_asset(asset) and any(
            x.severity is Severity.CRITICAL for x in check_asset(asset)):
        return zero
    extra = asset.tax.sec179 + asset.tax.special_allowance if year == pis else zero
    if asset.disposed:
        if asset.disposed.year == pis:
            # Property placed in service and disposed of in the same year gets
            # no regular depreciation (Treas. Reg. §1.168(d)-1(b)(3)(ii)).
            return extra
        if year > asset.disposed.year:
            return zero
    rows = _full_tax_schedule(asset)
    idx = year - pis
    regular = rows[idx] if idx < len(rows) else zero
    if asset.disposed and year == asset.disposed.year:
        frac = disposal_year_fraction(asset.tax.convention, asset.disposed)
        regular = (regular * (Decimal(frac.numerator) / Decimal(frac.denominator))).round_cents()
    return regular + extra


def _months_in_year(asset: DepreciableAsset, year: int) -> int:
    start = asset.placed_in_service.year * 12 + asset.placed_in_service.month - 1
    end = start + asset.book.useful_life_months  # exclusive
    if asset.disposed:
        end = min(end, asset.disposed.year * 12 + asset.disposed.month - 1)
    lo, hi = max(start, year * 12), min(end, year * 12 + 12)
    return max(0, hi - lo)


def book_depreciation(asset: DepreciableAsset, year: int) -> Money:
    zero = Money(0, asset.cost.currency)
    if not asset.depreciable or year < asset.placed_in_service.year:
        return zero
    life = asset.book.useful_life_months
    base = asset.cost - asset.book.salvage
    months_before = sum(_months_in_year(asset, y) for y in range(asset.placed_in_service.year, year))
    months_now = _months_in_year(asset, year)
    before = (base * (Decimal(months_before) / life)).round_cents()
    through = (base * (Decimal(months_before + months_now) / life)).round_cents()
    return through - before


@dataclass(frozen=True)
class DepreciationRow:
    year: int
    book: Money
    tax: Money
    book_accumulated: Money
    tax_accumulated: Money

    @property
    def difference(self) -> Money:
        """Tax minus book; positive means a larger deduction for tax."""
        return self.tax - self.book


def schedule(asset: DepreciableAsset, first: int, last: int) -> list[DepreciationRow]:
    rows, b_acc, t_acc = [], Money(0), Money(0)
    for y in range(asset.placed_in_service.year, last + 1):
        b, t = book_depreciation(asset, y), tax_depreciation(asset, y)
        b_acc, t_acc = b_acc + b, t_acc + t
        if y >= first:
            rows.append(DepreciationRow(y, b, t, b_acc, t_acc))
    return rows


def difference_adjustment(asset: DepreciableAsset, year: int, expense_account: str) -> TaxAdjustment | None:
    """A temporary tax-only adjustment for the year's book/tax difference.
    It is a proposal for the preparer to post; the books stay as they are."""
    diff = tax_depreciation(asset, year) - book_depreciation(asset, year)
    if diff == Money(0):
        return None
    return TaxAdjustment(f"DEPR-{asset.asset_id}-{year}", expense_account, diff, "temporary",
                         f"Book-tax depreciation difference for asset {asset.asset_id} in {year}",
                         asset.tax.citation)
