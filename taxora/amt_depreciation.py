"""Post-1986 depreciation adjustment (Form 1065 Schedule K line 17a, Form 1120-S Schedule K
line 15a) for MACRS property placed in service after 1998, from an asset list.

Sources (read-only, gitignored references/federal/irs/2025/):
- Instructions for Form 1065 (2025), i1065--2025.pdf, Code A. Line 17a, and Instructions for
  Form 1120-S (2025), i1120s--2025.pdf, Line 15a: for property placed in service after 1998,
  refigure only property depreciated for the regular tax with the 200% declining balance method;
  for the AMT use the 150% declining balance method, switching to straight line, with the same
  convention and recovery period; no adjustment for property eligible for a special
  depreciation allowance or for the section 179 deduction; the adjustment is the regular tax
  deduction minus the AMT deduction (negative when the AMT deduction is larger).
- Instructions for Form 6251 (2025), i6251--2025.pdf, Line 2l: residential rental property, and
  other section 1250 property depreciated with the straight line method, placed in service after
  1998 are not refigured; property depreciated with 150% DB or straight line, or under ADS, is not
  refigured; a special allowance property elected out of the allowance is not refigured if placed
  in service after 2015; Rev. Proc. 89-15 governs short years and dispositions.
- Publication 946 (2025), p946.pdf (SHA-256 07fadfb2...04c4, the pin taxora/macrs.py uses):
  Tables A-1 to A-5 (regular tax, through taxora.macrs) and Tables A-14 to A-18, 150% declining
  balance method, half-year and mid-quarter conventions, recovery periods 3, 5, 7 and 10 years.
  Every column below was read from the PDF and sums to exactly 100 percent.

Out of scope and refused: property placed in service before 1999 (AMT class lives), section 1250
property not on straight line, short tax years and property disposed of in the year (Rev. Proc.
89-15), special allowance property elected out of the allowance and placed in service before 2016
(the entity instructions say no adjustment, Form 6251 says it may need one), and depreciation
capitalized to inventory (the preparer adds that part by hand).

Amounts are exact cents. Each asset's regular and AMT schedules are rounded half up each year
and the last recovery year absorbs the rounding, as taxora.macrs.schedule does.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora import macrs
from taxora.source_registry import require_verified

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
METHODS = ("200DB", "150DB", "SL", "ADS")
ALLOWANCE = ("not_eligible", "claimed", "elected_out")
ASSET_KEYS = {"asset_id", "placed_in_service_year", "basis", "regular_method", "recovery_years",
              "convention", "section_1250", "special_allowance"}

# Publication 946 (2025) Tables A-14 (half-year) and A-15 to A-18 (mid-quarter, quarters 1-4),
# 150% declining balance method, percent per recovery year.
_AMT_PCT = {
    "half_year": {
        3: ("25.0", "37.5", "25.0", "12.5"),
        5: ("15.00", "25.50", "17.85", "16.66", "16.66", "8.33"),
        7: ("10.71", "19.13", "15.03", "12.25", "12.25", "12.25", "12.25", "6.13"),
        10: ("7.50", "13.88", "11.79", "10.02", "8.74", "8.74", "8.74", "8.74", "8.74", "8.74", "4.37"),
    },
    "mid_quarter_q1": {
        3: ("43.75", "28.13", "25.00", "3.12"),
        5: ("26.25", "22.13", "16.52", "16.52", "16.52", "2.06"),
        7: ("18.75", "17.41", "13.68", "12.16", "12.16", "12.16", "12.16", "1.52"),
        10: ("13.13", "13.03", "11.08", "9.41", "8.71", "8.71", "8.71", "8.71", "8.71", "8.71", "1.09"),
    },
    "mid_quarter_q2": {
        3: ("31.25", "34.38", "25.00", "9.37"),
        5: ("18.75", "24.38", "17.06", "16.76", "16.76", "6.29"),
        7: ("13.39", "18.56", "14.58", "12.22", "12.22", "12.22", "12.23", "4.58"),
        10: ("9.38", "13.59", "11.55", "9.82", "8.73", "8.73", "8.73", "8.73", "8.73", "8.73", "3.28"),
    },
    "mid_quarter_q3": {
        3: ("18.75", "40.63", "25.00", "15.62"),
        5: ("11.25", "26.63", "18.64", "16.56", "16.57", "10.35"),
        7: ("8.04", "19.71", "15.48", "12.27", "12.28", "12.27", "12.28", "7.67"),
        10: ("5.63", "14.16", "12.03", "10.23", "8.75", "8.75", "8.75", "8.74", "8.75", "8.74", "5.47"),
    },
    "mid_quarter_q4": {
        3: ("6.25", "46.88", "25.00", "21.87"),
        5: ("3.75", "28.88", "20.21", "16.40", "16.41", "14.35"),
        7: ("2.68", "20.85", "16.39", "12.87", "12.18", "12.18", "12.19", "10.66"),
        10: ("1.88", "14.72", "12.51", "10.63", "9.04", "8.72", "8.72", "8.72", "8.72", "8.71", "7.63"),
    },
}


class AmtDepreciationError(ValueError):
    pass


def _check_tables():
    out = {}
    for convention, periods in _AMT_PCT.items():
        out[convention] = {}
        for period, pcts in periods.items():
            rates = tuple(Decimal(p) / Decimal(100) for p in pcts)
            if len(rates) != period + 1 or sum(rates) != Decimal(1):
                raise AmtDepreciationError(f"150% DB {convention} {period}-year table is not whole.")
            out[convention][period] = rates
    return out


_AMT_RATES = _check_tables()


def amt_rates(recovery_years, convention="half_year"):
    """Publication 946 Tables A-14 to A-18 rates as exact Decimal fractions."""
    require_verified("p946", 2025)
    if convention not in _AMT_RATES:
        raise AmtDepreciationError("Unsupported convention for the AMT 150% declining balance tables.")
    if type(recovery_years) is not int or recovery_years not in _AMT_RATES[convention]:
        raise AmtDepreciationError("The AMT 150% declining balance tables here cover 3, 5, 7 and 10-year property.")
    return _AMT_RATES[convention][recovery_years]


def _schedule(basis, rates):
    rows = [(basis * r).quantize(CENT, rounding=ROUND_HALF_UP) for r in rates]
    rows[-1] += basis.quantize(CENT, rounding=ROUND_HALF_UP) - sum(rows, ZERO)
    return rows


def _money(value, what):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise AmtDepreciationError(f"{what} must be an amount.")
    try:
        d = Decimal(str(value))
    except Exception:
        raise AmtDepreciationError(f"{what} must be an amount.") from None
    if not d.is_finite() or d < 0 or d != d.quantize(CENT):
        raise AmtDepreciationError(f"{what} must be a nonnegative amount in cents.")
    return d


def asset_adjustment(asset, *, tax_year=2025):
    """One asset's regular and AMT depreciation for the tax year and the line 17a/15a amount."""
    require_verified("i1065", 2025)
    require_verified("i1120s", 2025)
    require_verified("i6251", 2025)
    if type(asset) is not dict or set(asset) != ASSET_KEYS:
        raise AmtDepreciationError("Each asset needs exactly: " + ", ".join(sorted(ASSET_KEYS)) + ".")
    aid = asset["asset_id"]
    if type(aid) is not str or not aid.strip():
        raise AmtDepreciationError("asset_id must be a nonempty string.")
    year = asset["placed_in_service_year"]
    if type(year) is not int or year > tax_year:
        raise AmtDepreciationError(f"Asset {aid}: placed_in_service_year must be a year no later than {tax_year}.")
    if year < 1999:
        raise AmtDepreciationError(f"Asset {aid}: property placed in service before 1999 is refigured over its "
                                   "AMT class life, which is not built.")
    basis = _money(asset["basis"], f"Asset {aid} basis")
    method = asset["regular_method"]
    if method not in METHODS:
        raise AmtDepreciationError(f"Asset {aid}: regular_method must be one of {', '.join(METHODS)}.")
    allowance = asset["special_allowance"]
    if allowance not in ALLOWANCE:
        raise AmtDepreciationError(f"Asset {aid}: special_allowance must be one of {', '.join(ALLOWANCE)}.")
    if type(asset["section_1250"]) is not bool:
        raise AmtDepreciationError(f"Asset {aid}: section_1250 must be true or false.")
    row = {"asset_id": aid, "placed_in_service_year": year, "basis": basis, "regular": None, "amt": None,
           "adjustment": ZERO}
    if asset["section_1250"]:
        if method not in ("SL", "ADS"):
            raise AmtDepreciationError(f"Asset {aid}: section 1250 property not on straight line is refigured "
                                       "with straight line, which is not built.")
        row["reason"] = "section 1250 property on straight line: not refigured"
        return row
    if method != "200DB":
        row["reason"] = f"{method} for the regular tax: not refigured"
        return row
    if allowance == "claimed":
        row["reason"] = "special depreciation allowance property: not refigured"
        return row
    if allowance == "elected_out" and year < 2016:
        raise AmtDepreciationError(f"Asset {aid}: special allowance property elected out and placed in service "
                                   "before 2016 is not built (the entity and Form 6251 instructions differ).")
    if allowance == "elected_out":
        row["reason"] = "special allowance property elected out, placed in service after 2015: not refigured"
        return row
    period, convention = asset["recovery_years"], asset["convention"]
    try:
        regular_rates = macrs.rates(period, convention)
    except macrs.MacrsError as e:
        raise AmtDepreciationError(f"Asset {aid}: {e}") from None
    if len(regular_rates) - 1 != period or period not in (3, 5, 7, 10):
        raise AmtDepreciationError(f"Asset {aid}: 200% declining balance property is 3, 5, 7 or 10-year property.")
    index = tax_year - year
    regular = _schedule(basis, regular_rates)
    amt = _schedule(basis, amt_rates(period, convention))
    row["recovery_year"] = index + 1
    row["regular"] = regular[index] if index < len(regular) else ZERO
    row["amt"] = amt[index] if index < len(amt) else ZERO
    row["adjustment"] = row["regular"] - row["amt"]
    row["reason"] = "200% declining balance refigured with 150% declining balance"
    return row


def post1986_adjustment(assets, *, tax_year=2025, short_year=False, disposals=False):
    """Schedule K line 17a (Form 1065) or 15a (Form 1120-S) from an asset list for a full tax year."""
    if short_year:
        raise AmtDepreciationError("Short tax years follow Rev. Proc. 89-15, which is not built.")
    if disposals:
        raise AmtDepreciationError("Property disposed of in the year follows Rev. Proc. 89-15, which is not built.")
    if type(assets) not in (list, tuple):
        raise AmtDepreciationError("assets must be a list.")
    rows = [asset_adjustment(a, tax_year=tax_year) for a in assets]
    ids = [r["asset_id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise AmtDepreciationError("Each asset_id must be used once.")
    return {
        "assets": rows,
        "regular": sum((r["regular"] or ZERO for r in rows), ZERO),
        "amt": sum((r["amt"] or ZERO for r in rows), ZERO),
        "adjustment": sum((r["adjustment"] for r in rows), ZERO),
        "review": ["Depreciation capitalized to inventory is refigured too (the instructions' last paragraph); "
                   "add that part by hand if any depreciation was capitalized."],
    }
