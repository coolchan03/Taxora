"""Special (bonus) depreciation allowance rates, tax years 2024 and 2025.

Sources: Instructions for Form 4562:
  * 2025 (https://www.irs.gov/instructions/i4562, i4562--2025.pdf sha256 5c1c95b7...):
    property acquired and placed in service after January 19, 2025: 100% allowance (P.L. 119-21);
    a taxpayer may instead elect 40% (60% for long production period property and certain
    aircraft) for the first tax year ending after January 19, 2025; qualified property
    acquired before January 20, 2025 and placed in service in 2025: 40% (60% long production
    or aircraft).
  * 2024 (https://www.irs.gov/pub/irs-prior/i4562--2024.pdf, sha256
    481c54f34347261dc50346c53cb0a6638344743f1c89bfd2d9212b30e9045529, "What's New"):
    qualified property placed in service after December 31, 2023 and before January 1, 2025
    gets a 60% allowance; property with a long production period and certain aircraft gets
    80%. No 100% allowance applies to 2024 placements.

Election-out statement text: election_out_statement, from the printed 2025 Form 4562 instructions
(https://www.irs.gov/pub/irs-prior/i4562--2025.pdf, sha256 5c1c95b7...). Acquisition-date edge cases
beyond the before/after January 19/20, 2025 split are not implemented.
rate() covers 2024 and 2025; placed_in_service_rate() (end of file) covers placements in 2018-2024 from each year's instructions.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

TAX_YEAR = 2025
SOURCE = "irs-4562-instructions-2025"
RATE_100 = Decimal("1.00")
RATE_80 = Decimal("0.80")
RATE_60 = Decimal("0.60")
RATE_40 = Decimal("0.40")


def _year(tax_year: int) -> None:
    if tax_year not in (2024, 2025) or type(tax_year) is not int:
        raise ValueError(f"Bonus depreciation rates are pinned for 2024 and 2025 only; not {tax_year}.")


def rate(tax_year: int, *, acquired_after_jan19_2025: bool, long_production_or_aircraft: bool,
         elect_transitional: bool = False) -> Decimal:
    """Special depreciation allowance rate for property placed in service in tax_year.

    For 2024, property is placed in service after December 31, 2023 and before January 1,
    2025.  The 2025 January 19/20 acquisition categories and the transitional 40% election
    do not exist for 2024, so passing them for 2024 is refused.
    """
    _year(tax_year)
    if not isinstance(acquired_after_jan19_2025, bool) or not isinstance(long_production_or_aircraft, bool):
        raise ValueError("Acquisition date and property class flags must be booleans.")
    if not isinstance(elect_transitional, bool):
        raise ValueError("The transitional election flag must be a boolean.")
    if tax_year == 2024:
        if acquired_after_jan19_2025 or elect_transitional:
            raise ValueError("The January 19, 2025 acquisition categories and transitional election apply only to 2025.")
        return RATE_80 if long_production_or_aircraft else RATE_60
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


def election_out_statement(tax_year: int, property_class: str) -> str:
    """Statement text for the Form 4562 Part II line 14 election out (per class of property).

    Wording from the printed Instructions for Form 4562, "Election out" (2025 sha256
    5c1c95b7...; the 2024 instructions use the same words, sha256 481c54f3...), which requires
    the statement to name the class of property and say that no special depreciation
    allowance is claimed for that class.
    """
    _year(tax_year)
    if not isinstance(property_class, str) or not property_class.strip():
        raise ValueError("Name the class of property for the election out.")
    cls = property_class.strip()
    return (f"Election out under Form 4562 line 14 for class of property: {cls}. "
            f"For this class, you are not to claim any special depreciation allowance.")


# ---- Eligibility and category rates (i4562--2025, "Special Depreciation Allowance", sha256 5c1c95b7...) ----
RATE_50 = Decimal("0.50")
QUALIFIED_KINDS = ("macrs_tangible", "software", "water_utility", "film_tv_theatrical", "sound_recording")


def special_allowance_rate(*, kind: str, acquired: str, recovery_period: int = 0, long_production_or_aircraft: bool = False,
                           elect_40_percent: bool = False, listed_business_use_percent="100", ads_required: bool = False,
                           disposed_same_year: bool = False, converted_to_personal_same_year: bool = False,
                           section_168k9_property: bool = False, elected_out: bool = False,
                           sound_recording_commenced_after_jul4_2025: bool = False, planted_or_grafted: str = "") -> dict:
    """Rate and the reasons it is zero. kind: a qualified property kind, "specified_plant" or "reuse_recycling".

    acquired: "after_jan19_2025" (100%, or the 40%/60% election for the first tax year ending after January 19, 2025)
    or "before_jan20_2025" (40%, 60% for long-production or aircraft). Property placed in service in 2025 only.
    planted_or_grafted (specified plants): "after_jan19_2025" (100%, 40% by election) or "jan1_to_jan19_2025" (40% by election only).
    Refused (ValueError): an unknown kind or date, a MACRS recovery period above 20 years or missing, a non-boolean flag, a listed-property
    business-use percentage outside 0-100.
    Not built: qualified production property (section 168(n)) - the instructions list it without defining the rate.
    """
    flags = (long_production_or_aircraft, elect_40_percent, ads_required, disposed_same_year, converted_to_personal_same_year,
             section_168k9_property, elected_out, sound_recording_commenced_after_jul4_2025)
    if any(type(f) is not bool for f in flags):
        raise ValueError("Special depreciation flags must be booleans.")
    pct = money(str(listed_business_use_percent))
    if not Decimal("0") <= pct <= Decimal("100"):
        raise ValueError("Listed property business-use percentage must be between 0 and 100.")
    reasons = []
    if elected_out:
        reasons.append("elected out of the special depreciation allowance for this class")
    if ads_required:
        reasons.append("property required to be depreciated under ADS")
    if disposed_same_year:
        reasons.append("placed in service and disposed of in the same tax year")
    if converted_to_personal_same_year:
        reasons.append("converted to personal use in the year it was acquired")
    if section_168k9_property:
        reasons.append("property described in section 168(k)(9)")
    if pct <= Decimal("50"):
        reasons.append("listed property used 50% or less in a qualified business use")
    if kind == "reuse_recycling":
        return {"rate": ZERO_RATE if reasons else RATE_50, "reasons": reasons}
    if kind == "specified_plant":
        if planted_or_grafted == "after_jan19_2025":
            return {"rate": ZERO_RATE if reasons else (RATE_40 if elect_40_percent else RATE_100), "reasons": reasons}
        if planted_or_grafted == "jan1_to_jan19_2025":
            if not elect_40_percent:
                reasons.append("plants planted before January 20, 2025 get 40% only by election")
            return {"rate": ZERO_RATE if reasons else RATE_40, "reasons": reasons}
        raise ValueError("Specified plant needs planted_or_grafted of after_jan19_2025 or jan1_to_jan19_2025.")
    if kind not in QUALIFIED_KINDS:
        raise ValueError(f"Special depreciation kind must be one of {QUALIFIED_KINDS}, specified_plant or reuse_recycling.")
    if kind == "macrs_tangible":
        if not isinstance(recovery_period, int) or isinstance(recovery_period, bool) or recovery_period <= 0:
            raise ValueError("Tangible MACRS property needs a recovery period in years.")
        if recovery_period > 20:
            reasons.append("recovery period above 20 years")
    if kind == "sound_recording" and not sound_recording_commenced_after_jul4_2025:
        reasons.append("sound recording production did not commence in a tax year ending after July 4, 2025")
    if acquired not in ("after_jan19_2025", "before_jan20_2025"):
        raise ValueError("acquired must be after_jan19_2025 or before_jan20_2025.")
    if reasons:
        return {"rate": ZERO_RATE, "reasons": reasons}
    after = acquired == "after_jan19_2025"
    return {"rate": rate(TAX_YEAR, acquired_after_jan19_2025=after, long_production_or_aircraft=long_production_or_aircraft,
                         elect_transitional=elect_40_percent and after), "reasons": []}


ZERO_RATE = Decimal("0.00")


# ---- Earlier placed-in-service years, 2018-2024 (each year's Instructions for Form 4562, "Special Depreciation
# Allowance", read 2026-12-24 from irs.gov/pub/irs-prior) ----
HISTORICAL_SOURCES = {
    2018: ("i4562--2018.pdf", "cff9936c80df473de7ddd398040218087422104c2d1512c7be415cbebce47ebf"),
    2019: ("i4562--2019.pdf", "ecfabf0a4df9c72212e66212738872ebc7fcaa8e49c5a2b508a3fdd332ef1499"),
    2020: ("i4562--2020.pdf", "3bf460e2602221beb8ed46d3d25cdbea3edae46adf6c18eccd405fd9a87c350d"),
    2021: ("i4562--2021.pdf", "0b999eb3d9b3863b8ce514146dbad0654a6b7f4958fc56c886596c3231321a08"),
    2022: ("i4562--2022.pdf", "cf7c3fc1fe4b5c0213c9a31ff3c0e0ee610ee2820eb1ecf9fe97cd5838da58c7"),
    2023: ("i4562--2023.pdf", "07f9791a0f3bde763ad2665cb4edcf2cae8b22bf819d3d011f8eac876ee4d1c0"),
    2024: ("i4562--2024.pdf", "481c54f34347261dc50346c53cb0a6638344743f1c89bfd2d9212b30e9045529"),
}
# Property acquired after September 27, 2017: "placed in service before January 1, 2023 (or before January 1, 2024,
# for certain property with a long production period and certain aircraft), is eligible for a special depreciation
# allowance of 100%" (2018-2022); 2023: 80% (long production and aircraft 100%); 2024: 60% (80%).
AFTER_SEPT27_2017 = {2018: (RATE_100, RATE_100), 2019: (RATE_100, RATE_100), 2020: (RATE_100, RATE_100),
                     2021: (RATE_100, RATE_100), 2022: (RATE_100, RATE_100), 2023: (RATE_80, RATE_100),
                     2024: (RATE_60, RATE_80)}
# Property acquired before September 28, 2017: 2018 "40% ... long production period and certain aircraft ... 50%";
# 2019 30% (40%); 2020 only long production period property and certain aircraft, 30%.
RATE_30 = Decimal("0.30")
BEFORE_SEPT28_2017 = {2018: (RATE_40, RATE_50), 2019: (RATE_30, RATE_40), 2020: (None, RATE_30)}


def placed_in_service_rate(year: int, *, acquired_after_sept27_2017: bool, long_production_or_aircraft: bool) -> Decimal:
    """Special allowance rate for qualified property placed in service in calendar year 2018-2024.

    For 2025 placements use rate() or special_allowance_rate(), which follow the January 19, 2025 split. Specified plants,
    qualified reuse and recycling property and elections (out, or the 2017 50% election) aren't covered here.
    """
    if type(year) is not int or year not in HISTORICAL_SOURCES:
        raise ValueError(f"Placed-in-service rates here cover 2018-2024; not {year}.")
    if type(acquired_after_sept27_2017) is not bool or type(long_production_or_aircraft) is not bool:
        raise ValueError("Acquisition date and property class flags must be booleans.")
    if acquired_after_sept27_2017:
        return AFTER_SEPT27_2017[year][1 if long_production_or_aircraft else 0]
    pair = BEFORE_SEPT28_2017.get(year)
    r = None if pair is None else pair[1 if long_production_or_aircraft else 0]
    if r is None:
        raise ValueError(f"Property acquired before September 28, 2017 and placed in service in {year} is not "
                         "qualified property for the special allowance (the instructions end the phase-down in "
                         "2019, or 2020 for long production period property and certain aircraft).")
    return r
