"""MACRS General Depreciation System, half-year convention, Table A-1 rates.

Scope (deliberately limited):
- Recovery periods 3, 5, 7, 10, 15 and 20 years.
- Half-year convention only. Mid-quarter and mid-month conventions are not
  implemented and are rejected by the caller (not supported here).
- No Section 179, bonus depreciation, ADS, listed-property limits, or
  dispositions/recapture. Those belong in other modules.

Rates are percentages from IRS Publication 946, Table A-1 (3-, 5-, 7-, 10-,
15- and 20-year half-year rows), stored as exact decimal strings. All six rows
were checked against the official IRS Publication 946 PDF
(https://www.irs.gov/pub/irs-pdf/p946.pdf, Table A-1 on printed page 71 of the
copy read in cycle 14). tests/test_macrs.py pins the exact published values.

Every table is checked to sum to exactly 1 and to have period+1 rows.
Amounts are Decimal, rounded half-up to whole cents; the final recovery year
absorbs rounding so cumulative depreciation equals basis exactly.
"""
from decimal import Decimal, ROUND_HALF_UP

VERSION = "2025.US.4562.macrs-hy-gds.1"
SOURCE = "IRS Publication 946, Table A-1 (General Depreciation System, half-year convention)"

# Percentages per recovery year (exact decimal strings).
_TABLES_PCT = {
    3: ("33.33", "44.45", "14.81", "7.41"),
    5: ("20.00", "32.00", "19.20", "11.52", "11.52", "5.76"),
    7: ("14.29", "24.49", "17.49", "12.49", "8.93", "8.92", "8.93", "4.46"),
    10: ("10.00", "18.00", "14.40", "11.52", "9.22", "7.37", "6.55", "6.55", "6.56", "6.55", "3.28"),
    15: ("5.00", "9.50", "8.55", "7.70", "6.93", "6.23", "5.90", "5.90", "5.91", "5.90",
         "5.91", "5.90", "5.91", "5.90", "5.91", "2.95"),
    20: ("3.750", "7.219", "6.677", "6.177", "5.713", "5.285", "4.888", "4.522",
         "4.462", "4.461", "4.462", "4.461", "4.462", "4.461", "4.462", "4.461",
         "4.462", "4.461", "4.462", "4.461", "2.231"),
}

CENT = Decimal("0.01")


class MacrsError(ValueError):
    pass


def _tables():
    out = {}
    for period, pcts in _TABLES_PCT.items():
        rates = tuple(Decimal(p) / Decimal(100) for p in pcts)
        if len(rates) != period + 1:
            raise MacrsError(f"{period}-year table has {len(rates)} rows, expected {period + 1}.")
        if sum(rates) != Decimal(1):
            raise MacrsError(f"{period}-year table sums to {sum(rates)}, not 1.")
        out[period] = rates
    return out


_RATES = _tables()


def rates(recovery_years):
    """Half-year Table A-1 rates as exact Decimal fractions."""
    if type(recovery_years) is not int or recovery_years not in _RATES:
        raise MacrsError("Unsupported MACRS recovery period.")
    return _RATES[recovery_years]


def schedule(basis, recovery_years):
    """Yearly MACRS depreciation for a basis, half-year convention, to cents."""
    if type(basis) is not Decimal or not basis.is_finite():
        raise MacrsError("Basis must be a finite Decimal.")
    if basis < 0:
        raise MacrsError("Basis cannot be negative.")
    target = basis.quantize(CENT, rounding=ROUND_HALF_UP)
    rows = []
    total = Decimal("0.00")
    for year, rate in enumerate(rates(recovery_years), start=1):
        amount = (basis * rate).quantize(CENT, rounding=ROUND_HALF_UP)
        rows.append({"recovery_year": year, "rate": rate, "amount": amount})
        total += amount
    rows[-1]["amount"] = rows[-1]["amount"] + (target - total)
    return rows
