"""New York 2025 Form IT-214, Claim for Real Property Tax Credit for Homeowners and Renters, lines 1-20.

Sources (pinned in data/ny-2025-sources-sha256.json, read 2026-12-24): it214_2025_fill_in_2d.pdf (sha256 15035212...)
and the instructions it214i_2025.pdf (sha256 e8cc5a14...):
  Step 2: lines 1 and 2 must be yes and lines 3, 4 and 5 no, or there is no credit; line 6 (nursing home) needs a
    statement, so it is refused here; line 7 (anyone 65 or older on January 1, 2026) picks Table A.
  Step 3: 8 = federal AGI (not below zero; joint claims combine it); more than $18,000 gives no credit;
    9 = Table 1 rate (0.035 up to $3,000 ... 0.065 for $14,001-$18,000); 10 = 8 x 9.
  Step 4: renters 11 = rent paid (no subsidized part); 12 = 50%, 75%, 80%, 85% or 100% of line 11 by what the rent
    includes; 13 = 12 / months rented, more than $450 gives no credit; 14 = 25% of 12. Homeowners 15 = real
    property taxes paid (less any STAR credit), 16 = special assessments, 17 = 15 + 16.
  Step 5: 18 = 14 + 17 (a part-year owner and renter adds both, as the instructions say); 19 = line 10; no credit
    when 18 is zero or less or 19 is 18 or more; 20 = Table A (65 or older) or Table B, by line 8. Line 20 goes to
    Form IT-201 line 67. The 2025 form gives the table amount itself on line 20 (the department's credit page
    notes that years before 2025 follow their own instructions).
Whole dollars, 50 cents up. Refused: an unreviewed input, a nursing home resident, negative amounts.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "New York IT-214"
ZERO = Decimal("0")
RATES = ((3000, "0.035"), (5000, "0.040"), (7000, "0.045"), (9000, "0.050"), (11000, "0.055"), (14000, "0.060"),
         (18000, "0.065"))
TABLE_A = ((3000, 375), (5000, 330), (7000, 300), (9000, 260), (11000, 230), (14000, 200), (18000, 150))
TABLE_B = ((5000, 75), (9000, 70), (14000, 60), (18000, 50))
RENT_SHARE = {"heat_gas_electricity_furnishings_board": "0.5", "heat_gas_electricity_furnishings": "0.75",
              "heat_gas_electricity": "0.8", "heat_or_heat_and_gas": "0.85", "none": "1"}


def _whole(x):
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


def _amount(label, v):
    try:
        x = Decimal(str(v if v not in (None, "") else "0").replace(",", ""))
    except Exception:
        raise ValueError(f"{_P} {label}: enter an amount.") from None
    if not x.is_finite() or x < 0:
        raise ValueError(f"{_P} {label}: enter an amount of zero or more.")
    return _whole(x)


def _band(table, agi):
    for top, value in table:
        if agi <= top:
            return value
    return None


def compute_it214(*, federal_agi, full_year_resident, same_residence_six_months, property_over_85000,
                  claimed_as_dependent, exempt_residence, nursing_home=False, age_65_or_older=False, rent_paid="0",
                  rent_includes="none", months_rented=0, property_taxes="0", special_assessments="0", reviewed=False):
    require_state_package("NY")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    for name, v in (("full_year_resident", full_year_resident), ("same_residence_six_months", same_residence_six_months),
                    ("property_over_85000", property_over_85000), ("claimed_as_dependent", claimed_as_dependent),
                    ("exempt_residence", exempt_residence), ("nursing_home", nursing_home),
                    ("age_65_or_older", age_65_or_older)):
        if not isinstance(v, bool):
            raise ValueError(f"{_P} {name}: answer yes or no.")
    if nursing_home:
        raise ValueError(f"{_P} line 6: a nursing home resident attaches a statement on income and rent; "
                         "that claim is not supported.")
    if rent_includes not in RENT_SHARE:
        raise ValueError(f"{_P} line 12: rent_includes must be one of " + ", ".join(RENT_SHARE) + ".")
    l = {"1": full_year_resident, "2": same_residence_six_months, "3": property_over_85000,
         "4": claimed_as_dependent, "5": exempt_residence, "6": nursing_home, "7": age_65_or_older}
    try:
        agi = Decimal(str(federal_agi).replace(",", ""))
    except Exception:
        raise ValueError(f"{_P} line 8: enter federal adjusted gross income.") from None
    l["8"] = max(ZERO, _whole(agi))
    l["11"] = _amount("line 11", rent_paid)
    try:
        months = int(months_rented)
    except (TypeError, ValueError):
        raise ValueError(f"{_P} line 13: months rented must be a whole number.") from None
    if not 0 <= months <= 12 or (l["11"] and not months):
        raise ValueError(f"{_P} line 13: enter the months rent was paid (1 to 12).")
    l["12"] = _whole(l["11"] * Decimal(RENT_SHARE[rent_includes]))
    l["13"] = _whole(l["12"] / months) if months else ZERO
    l["14"] = _whole(l["12"] * Decimal("0.25"))
    l["15"], l["16"] = _amount("line 15", property_taxes), _amount("line 16", special_assessments)
    l["17"] = l["15"] + l["16"]
    stops = []
    if not (full_year_resident and same_residence_six_months):
        stops.append("lines 1-2")
    if property_over_85000 or claimed_as_dependent or exempt_residence:
        stops.append("lines 3-5")
    if l["8"] > 18000:
        stops.append("line 8 over $18,000")
    if l["13"] > 450:
        stops.append("line 13 over $450")
    l["9"] = Decimal(_band(RATES, l["8"]) or "0")
    l["10"] = _whole(l["8"] * l["9"])
    l["18"] = l["14"] + l["17"]
    l["19"] = l["10"]
    if l["18"] <= 0:
        stops.append("line 18 zero")
    elif l["19"] >= l["18"]:
        stops.append("line 19 not less than line 18")
    table = TABLE_A if age_65_or_older else TABLE_B
    l["20"] = ZERO if stops else Decimal(_band(table, l["8"]))
    l["no_credit"] = stops
    return l
