"""Colorado 2025 Form DR 0105 (Colorado Fiduciary Income Tax Return): lines 1-49.

Official pinned source (references/state-local/US-CO/2025/, SHA-256 in data/co-2025-sources-sha256.json):
  DR0105_2025.pdf (DR 0105 (09/03/25), filing guide pages 1-14 and form pages 1-3 of 9 at PDF pages 15-17).

Rules from the 2025 DR 0105 instructions: round all amounts to the nearest dollar.
  Line 4 = 2 + 3; line 7 = 5 + 6; line 8 = 4 - 7 (may be negative); line 10 = 8 - 9; line 11 = 1 + 10;
  line 12 = 4.4% of line 11 (zero when line 11 is zero or less); line 14 = 12 + 13; line 19 = lines 15-18, not
  more than line 14; line 20 = 14 - 19; line 22 = 20 + 21; line 43 = lines 23-42; line 46 = 22 - 43 plus penalty
  and interest when line 22 is greater than line 43; line 47 = 43 - 22 when positive; line 49 = 47 - line 48.
Entered, not computed: additions (2, 3), marijuana/natural medicine deduction (5), other subtractions (6),
  Schedule F alternative minimum tax (13), Schedule G and other nonrefundable credits (15-18), the DR 0619
  repayment (21), all payments and refundable credits (23-42), penalty (44), interest (45) and the amount
  credited to 2026 (48). Schedules A-D, E, F, G and the DR 0619 are not built here.
Refused: unreviewed input, nonresident estates and trusts (Schedule E is not built), a beneficiary allocation
  with the wrong sign or larger than line 8, credits over the tax on line 14, penalty or interest when there
  is no tax due, and the line 48 amount above the overpayment.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form DR 0105"
FORM_FILE = "DR0105_2025.pdf"
FORM_SHA256 = "db4a71e681dd83cbcaab9998bc1f9b52af367413b779248bd60789edaeb29a18"
SOURCES = ("https://tax.colorado.gov/sites/default/files/documents/DR0105_2025.pdf",)
RATE = Decimal("0.044")

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: Federal taxable income (Form 1041 line 23)",
    "business_meals_addback": "Line 2: Business meals deduction addback",
    "other_additions": "Line 3: Other additions to federal taxable income",
    "marijuana_deduction": "Line 5: Marijuana and natural medicine business deduction",
    "other_subtractions": "Line 6: Other subtractions from federal taxable income",
    "modifications_to_beneficiaries": "Line 9: Net modifications allocated to beneficiaries (signed)",
    "alternative_minimum_tax": "Line 13: Alternative minimum tax (Schedule F line 8)",
    "credits_schedule_g": "Line 15: Credits from Schedule G line 15",
    "enterprise_zone_credit": "Line 16: Nonrefundable enterprise zone credits (DR 1366)",
    "chips_zone_credit": "Line 17: Nonrefundable CHIPS zone credit (DR 1370)",
    "strategic_capital_credit": "Line 18: Strategic capital tax credit (DR 1330)",
    "credit_repayment": "Line 21: Repayment of credit (DR 0619)",
    "estimated_payments": "Line 23: Estimated tax, extension payments and credits",
    "colorado_withholding": "Line 24: Colorado income tax withheld",
    "lottery_withholding": "Line 25: W-2G lottery withholding",
    "conservation_easement_credit": "Line 26: Gross conservation easement credit (DR 1305G)",
    "innovative_vehicle_credit": "Line 27: Innovative motor vehicle and truck credit (DR 0617)",
    "business_personal_property_credit": "Line 28: Business personal property credit",
    "refundable_renewable_energy_credit": "Line 29: Refundable renewable energy tax credit (DR 1366)",
    "refundable_chips_zone_credit": "Line 30: Refundable CHIPS zone credit (DR 1370)",
    "composite_or_salt_parity_payment": "Line 31: Share of tax paid with composite return or SALT parity election",
    "employee_owned_business_credit": "Line 32: Credits for employee-owned businesses",
    "alternative_transportation_credit": "Line 33: Alternative transportation options credit",
    "heat_pump_credit": "Line 34: Heat pump credit (DR 1322)",
    "residential_energy_storage_credit": "Line 35: Refundable residential energy storage systems credit",
    "additional_dr0619_credit": "Line 36: Additional credit from DR 0619",
    "food_accessibility_credit": "Line 37: Food accessibility credit",
    "film_incentive_credit": "Line 38: Colorado film incentive credit",
    "greenhouse_gas_credit": "Line 39: Certified greenhouse gas avoidance credits",
    "lawn_equipment_credit": "Line 40: Electric-powered lawn equipment credit",
    "aircraft_modification_credit": "Line 41: Aircraft modification for unleaded fuel credit",
    "apprenticeship_credit": "Line 42: Apprenticeship credit",
    "penalty": "Line 44: Penalty",
    "interest": "Line 45: Interest",
    "apply_to_2026": "Line 48: Overpayment to be credited to 2026 estimated tax",
}

CREDIT_FIELDS = (
    ("estimated_payments", "23"), ("colorado_withholding", "24"), ("lottery_withholding", "25"),
    ("conservation_easement_credit", "26"), ("innovative_vehicle_credit", "27"),
    ("business_personal_property_credit", "28"), ("refundable_renewable_energy_credit", "29"),
    ("refundable_chips_zone_credit", "30"), ("composite_or_salt_parity_payment", "31"),
    ("employee_owned_business_credit", "32"), ("alternative_transportation_credit", "33"),
    ("heat_pump_credit", "34"), ("residential_energy_storage_credit", "35"), ("additional_dr0619_credit", "36"),
    ("food_accessibility_credit", "37"), ("film_incentive_credit", "38"), ("greenhouse_gas_credit", "39"),
    ("lawn_equipment_credit", "40"), ("aircraft_modification_credit", "41"), ("apprenticeship_credit", "42"),
)


def _line(name, value, *, signed=False):
    try:
        amount = whole(money("0" if value in (None, "") else value))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(FORM, name, f"{FORM} line {name}: enter a dollar amount.",
                     f"Type the amount for line {name} as a number.") from None
    if not amount.is_finite():
        raise refuse(FORM, name, f"{FORM} line {name}: enter a limited amount.",
                     f"Type the amount for line {name} as a number.")
    if amount < 0 and not signed:
        raise refuse(FORM, name, f"{FORM} line {name} cannot be negative.",
                     f"Enter zero or a positive amount on line {name}.")
    return amount


def compute_dr0105(*, federal_taxable_income, business_meals_addback="0", other_additions="0",
                   marijuana_deduction="0", other_subtractions="0", modifications_to_beneficiaries="0",
                   alternative_minimum_tax="0", credits_schedule_g="0", enterprise_zone_credit="0",
                   chips_zone_credit="0", strategic_capital_credit="0", credit_repayment="0",
                   estimated_payments="0", colorado_withholding="0", lottery_withholding="0",
                   conservation_easement_credit="0", innovative_vehicle_credit="0",
                   business_personal_property_credit="0", refundable_renewable_energy_credit="0",
                   refundable_chips_zone_credit="0", composite_or_salt_parity_payment="0",
                   employee_owned_business_credit="0", alternative_transportation_credit="0",
                   heat_pump_credit="0", residential_energy_storage_credit="0", additional_dr0619_credit="0",
                   food_accessibility_credit="0", film_incentive_credit="0", greenhouse_gas_credit="0",
                   lawn_equipment_credit="0", aircraft_modification_credit="0", apprenticeship_credit="0",
                   penalty="0", interest="0", apply_to_2026="0", nonresident=False, reviewed=False):
    """Colorado Form DR 0105 lines 1-49 from reviewed whole-dollar entries."""
    require_state_package("CO")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    if nonresident:
        raise refuse(FORM, "12", f"{FORM}: nonresident and part-year estates and trusts need Schedule E, which is not built.",
                     "Use the resident DR 0105 only; compute Schedule E by hand for a nonresident.")
    l = {
        "1": _line("1", federal_taxable_income, signed=True),
        "2": _line("2", business_meals_addback),
        "3": _line("3", other_additions),
        "5": _line("5", marijuana_deduction),
        "6": _line("6", other_subtractions),
        "9": _line("9", modifications_to_beneficiaries, signed=True),
        "13": _line("13", alternative_minimum_tax),
        "15": _line("15", credits_schedule_g),
        "16": _line("16", enterprise_zone_credit),
        "17": _line("17", chips_zone_credit),
        "18": _line("18", strategic_capital_credit),
        "21": _line("21", credit_repayment),
        "44": _line("44", penalty),
        "45": _line("45", interest),
        "48": _line("48", apply_to_2026),
    }
    for field, line in CREDIT_FIELDS:
        l[line] = _line(line, locals()[field])
    l["4"] = l["2"] + l["3"]
    l["7"] = l["5"] + l["6"]
    l["8"] = l["4"] - l["7"]
    mods, share = l["8"], l["9"]
    if mods >= 0 and not 0 <= share <= mods:
        raise refuse(FORM, "9", f"{FORM} line 9: for a positive line 8, the beneficiary share must be between 0 and line 8.",
                     "Enter the Schedule B share of the net modifications, zero or more and no more than line 8.")
    if mods < 0 and not mods <= share <= 0:
        raise refuse(FORM, "9", f"{FORM} line 9: for a negative line 8, the beneficiary share must be between line 8 and 0.",
                     "Enter the Schedule B share with the same negative sign, no larger than line 8.")
    l["10"] = mods - share
    l["11"] = l["1"] + l["10"]
    l["12"] = whole(l["11"] * RATE) if l["11"] > 0 else ZERO
    l["14"] = l["12"] + l["13"]
    nonrefundable = l["15"] + l["16"] + l["17"] + l["18"]
    if nonrefundable > l["14"]:
        raise refuse(FORM, "19", f"{FORM} line 19: nonrefundable credits cannot be more than the tax on line 14.",
                     "Carry the unused credit forward; enter no more than line 14.")
    l["19"] = nonrefundable
    l["20"] = l["14"] - l["19"]
    l["22"] = l["20"] + l["21"]
    l["43"] = sum((l[line] for _field, line in CREDIT_FIELDS), ZERO)
    if l["22"] > l["43"]:
        l["46"] = l["22"] - l["43"] + l["44"] + l["45"]
        l["47"] = ZERO
    else:
        if l["44"] or l["45"]:
            raise refuse(FORM, "44", f"{FORM} lines 44-45: penalty and interest apply only when line 22 is greater than line 43.",
                         "Enter zero penalty and interest when there is no tax due, or check lines 22 and 43.")
        l["46"] = ZERO
        l["47"] = l["43"] - l["22"]
    if l["48"] > l["47"]:
        raise refuse(FORM, "48", f"{FORM} line 48: the amount credited to 2026 cannot be more than the overpayment on line 47.",
                     "Enter no more than line 47, or zero.")
    l["49"] = l["47"] - l["48"]
    names = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19",
             "20", "21", "22", *[line for _field, line in CREDIT_FIELDS], "43", "44", "45", "46", "47", "48", "49"]
    return {name: l[name] for name in names}
