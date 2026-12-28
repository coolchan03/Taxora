from taxora.diagnostics import refuse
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
Only 2025 is pinned. Any other year raises.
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
        raise refuse('Form 4562', 'Depreciation', f"Bonus depreciation rates are pinned for 2024 and 2025 only; not {tax_year}.", 'Correct the value named in the message, then try again.')


def rate(tax_year: int, *, acquired_after_jan19_2025: bool, long_production_or_aircraft: bool,
         elect_transitional: bool = False) -> Decimal:
    """Special depreciation allowance rate for property placed in service in tax_year.

    For 2024, property is placed in service after December 31, 2023 and before January 1,
    2025.  The 2025 January 19/20 acquisition categories and the transitional 40% election
    do not exist for 2024, so passing them for 2024 is refused.
    """
    _year(tax_year)
    if not isinstance(acquired_after_jan19_2025, bool) or not isinstance(long_production_or_aircraft, bool):
        raise refuse('Form 4562', 'Depreciation', "Acquisition date and property class flags must be booleans.", 'Correct the value named in the message, then try again.')
    if not isinstance(elect_transitional, bool):
        raise refuse('Form 4562', 'Depreciation', "The transitional election flag must be a boolean.", 'Correct the value named in the message, then try again.')
    if tax_year == 2024:
        if acquired_after_jan19_2025 or elect_transitional:
            raise refuse('Form 4562', 'Depreciation', "The January 19, 2025 acquisition categories and transitional election apply only to 2025.", 'Correct the value named in the message, then try again.')
        return RATE_80 if long_production_or_aircraft else RATE_60
    if acquired_after_jan19_2025 and not elect_transitional:
        return RATE_100
    return RATE_60 if long_production_or_aircraft else RATE_40


def allowance(tax_year: int, depreciable_basis, **kwargs) -> Decimal:
    """Special depreciation allowance in dollars and cents (rounded half-up)."""
    basis = money(depreciable_basis)
    if basis < 0:
        raise refuse('Form 4562', 'Depreciation', "Depreciable basis cannot be negative.", 'Correct the value named in the message, then try again.')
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
        raise refuse('Form 4562', 'Depreciation', "Name the class of property for the election out.", 'Correct the value named in the message, then try again.')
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
        raise refuse('Form 4562', 'Depreciation', "Special depreciation flags must be booleans.", 'Correct the value named in the message, then try again.')
    pct = money(str(listed_business_use_percent))
    if not Decimal("0") <= pct <= Decimal("100"):
        raise refuse('Form 4562', 'Depreciation', "Listed property business-use percentage must be between 0 and 100.", 'Correct the value named in the message, then try again.')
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
        raise refuse('Form 4562', 'Depreciation', "Specified plant needs planted_or_grafted of after_jan19_2025 or jan1_to_jan19_2025.", 'Correct the value named in the message, then try again.')
    if kind not in QUALIFIED_KINDS:
        raise refuse('Form 4562', 'Depreciation', f"Special depreciation kind must be one of {QUALIFIED_KINDS}, specified_plant or reuse_recycling.", 'Correct the value named in the message, then try again.')
    if kind == "macrs_tangible":
        if not isinstance(recovery_period, int) or isinstance(recovery_period, bool) or recovery_period <= 0:
            raise refuse('Form 4562', 'Depreciation', "Tangible MACRS property needs a recovery period in years.", 'Use a supported tax year.')
        if recovery_period > 20:
            reasons.append("recovery period above 20 years")
    if kind == "sound_recording" and not sound_recording_commenced_after_jul4_2025:
        reasons.append("sound recording production did not commence in a tax year ending after July 4, 2025")
    if acquired not in ("after_jan19_2025", "before_jan20_2025"):
        raise refuse('Form 4562', 'Depreciation', "acquired must be after_jan19_2025 or before_jan20_2025.", 'Correct the value named in the message, then try again.')
    if reasons:
        return {"rate": ZERO_RATE, "reasons": reasons}
    after = acquired == "after_jan19_2025"
    return {"rate": rate(TAX_YEAR, acquired_after_jan19_2025=after, long_production_or_aircraft=long_production_or_aircraft,
                         elect_transitional=elect_40_percent and after), "reasons": []}


ZERO_RATE = Decimal("0.00")
