"""Minnesota 2025 Form M2 (Income Tax Return for Estates and Trusts): lines 1-42.

Official pinned sources (references/state-local/US-MN/2025/, SHA-256 in data/mn-2025-sources-sha256.json):
  m2-25.pdf (2025 Form M2, 5 pages) and m2-inst-25.pdf (2025 Form M2 Instructions, 21 pages).

Rules from the 2025 M2 and instructions:
  Round all amounts to whole dollars: drop less than 50 cents and increase 50 cents or more to the next
  higher dollar.
  Line 1 = federal taxable income (federal Form 1041 line 23); line 2 = fiduciary's deductions and losses
  not allowed by Minnesota (Schedule M2NM); line 3 = capital gain amount of a lump-sum distribution
  (federal Form 4972); line 4 = additions from Form M2 line 77, column E; line 5 = 1 + 2 + 3 + 4; line 6 =
  subtractions from line 77, column E; line 7 = fiduciary's income from non-Minnesota sources (Schedule
  M2NM); line 8 = 6 + 7; line 9 = 5 - 8 (Minnesota taxable net income); line 10 = tax from the 2025 M2
  rate schedule on line 9: 5.35% up to $23,810; $1,273.84 + 6.80% of the excess over $23,810 up to
  $94,590; $6,086.88 + 7.85% of the excess over $94,590 up to $165,205; $11,630.16 + 9.85% of the excess
  over $165,205 (zero when line 9 is zero or less); line 11 = tax from the S portion of an ESBT (Schedule
  M2SB); line 12 = Minnesota net investment income tax (Schedule NIIT); line 13 = Schedule M1LS +
  Schedule M2MT tax; line 14 = composite income tax for nonresident beneficiaries; line 15 = 10 + 11 + 12
  + 13 + 14.
  Lines 16-24 are nonrefundable credits (other state tax credit, film production, agricultural assets,
  state housing, short line railroad, manufactured home parks, line 22d research credit, line 23 other,
  line 24 carryover); line 25 = lines 16 through 21 + 22d + 23 + 24; line 26 = line 15 - line 25 (zero or
  less is left blank, shown as zero); line 27 = pass-through entity tax credit; line 28 = Minnesota income
  tax withheld; line 29 = total estimated tax and extension payments; line 30 = historic structure
  rehabilitation credit; line 31 = sustainable aviation fuel credit; line 32 = refundable research credit;
  line 33 = other refundable credits; line 34 = 27 + 28 + 29 + 30 + 31 + 32 + 33; line 35 = line 26 -
  line 34 when positive (tax due); line 36 = penalty; line 37 = interest; line 38 = trusts only additional
  charge for underpaying estimated tax (Schedule EST); line 39 = lines 35 + 36 + 37 + 38 when line 35 is
  positive (the form says: if you entered an amount on line 35, add lines 35 through 38); line 40 =
  line 34 - (line 26 + lines 36 through 38) when positive (overpayment); line 41 = amount of the
  overpayment applied to 2026 estimated tax (not more than line 40); line 42 = line 40 - line 41 (refund).
Refused: unreviewed input, bad or negative amounts (only lines 1, 7 and 9 may be negative), estate entries
  on line 38 (trusts only), and a 2026 estimated payment above the overpayment.
Entered, not computed: lines 2, 3, 4, 6, 7, 11-14, 16-24, 27-33, 36-38 and 41. Not built: lines 44-77
additions/subtractions detail and their allocation (Schedule KF), Schedule M2NM, M2SB, NIIT, M1LS, M2MT,
Schedule EST, the Schedule KF composite calculation, and the penalty/interest formulas printed in the
instructions (lines 36 and 37 are entered amounts).
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form M2"
FORM_FILE = "m2-25.pdf"
FORM_SHA256 = "d4e8460e736801e778a30c04cd4d40c2fbca5c05501ef6a697e150fc15a9f5cb"
INSTRUCTIONS_FILE = "m2-inst-25.pdf"
INSTRUCTIONS_SHA256 = "dcf3c3fab1e292329c032adf44b5cf7b12c7d8639c2cd5dc391f22a82b968cf9"
SOURCES = ("https://www.revenue.state.mn.us/sites/default/files/2026-07/m2-25.pdf",
           "https://www.revenue.state.mn.us/sites/default/files/2026-07/m2-inst-25.pdf")

ENTRY_CHOICES = {"entity_type": ("estate", "trust")}

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: Federal taxable income (federal Form 1041 line 23; signed)",
    "entity_type": "Fiduciary type (estate or trust; line 38 is trusts only)",
    "m2nm_deductions": "Line 2: Fiduciary's deductions and losses not allowed by Minnesota (Schedule M2NM)",
    "lump_sum_capital_gain": "Line 3: Capital gain amount of lump-sum distribution (federal Form 4972)",
    "additions": "Line 4: Additions from line 77, column E of Form M2",
    "subtractions": "Line 6: Subtractions from line 77, column E of Form M2",
    "non_minnesota_income": "Line 7: Fiduciary's income from non-Minnesota sources (Schedule M2NM; signed)",
    "esbt_tax": "Line 11: Tax from S portion of an electing small business trust (Schedule M2SB)",
    "niit": "Line 12: Minnesota net investment income tax (Schedule NIIT)",
    "m1ls_tax": "Line 13a: Tax from Schedule M1LS (lump-sum distribution)",
    "m2mt_tax": "Line 13b: Tax from Schedule M2MT (alternative minimum tax)",
    "composite_tax": "Line 14: Composite income tax for nonresident beneficiaries (Schedules KF)",
    "other_state_credit": "Line 16: Credit for taxes paid to another state",
    "film_production_credit": "Line 17: Film Production Tax Credit",
    "agricultural_assets_credit": "Line 18: Tax Credit for Owners of Agricultural Assets",
    "state_housing_credit": "Line 19: State Housing Tax Credit",
    "short_line_railroad_credit": "Line 20: Short Line Railroad Infrastructure Modernization Credit",
    "manufactured_home_park_credit": "Line 21: Credit for Sales of Manufactured Home Parks to Cooperatives",
    "research_credit_nonrefundable": "Line 22d: Nonrefundable Credit for Increasing Research Activities",
    "other_nonrefundable_credits": "Line 23: Other nonrefundable credits",
    "carryover_credits": "Line 24: Carryover credits from prior years",
    "pte_tax_credit": "Line 27: Pass-Through Entity Tax Credit",
    "mn_withholding": "Line 28: Minnesota income tax withheld",
    "estimated_payments": "Line 29: Total estimated tax payments and extension payments",
    "historic_structure_credit": "Line 30: Credit for Historic Structure Rehabilitation",
    "sustainable_aviation_fuel_credit": "Line 31: Credit for sustainable aviation fuel",
    "research_credit_refundable": "Line 32: Refundable Credit for Increasing Research Activities",
    "other_refundable_credits": "Line 33: Other refundable credits",
    "penalty": "Line 36: Penalty",
    "interest": "Line 37: Interest",
    "additional_est_charge": "Line 38: Trusts only: additional charge for underpaying estimated tax (Schedule EST)",
    "apply_to_2026": "Line 41: Overpayment applied to 2026 estimated tax (not more than line 40)",
    "reviewed": "I reviewed these entries",
}


def _tax(income):
    """Line 10 tax from the 2025 M2 tax table (instructions page 21); whole dollars, half-up."""
    if income <= 0:
        return ZERO
    if income <= Decimal("23810"):
        return whole(income * Decimal("0.0535"))
    if income <= Decimal("94590"):
        return whole(Decimal("1273.84") + (income - Decimal("23810")) * Decimal("0.0680"))
    if income <= Decimal("165205"):
        return whole(Decimal("6086.88") + (income - Decimal("94590")) * Decimal("0.0785"))
    return whole(Decimal("11630.16") + (income - Decimal("165205")) * Decimal("0.0985"))


def _line(name, value, *, signed=False):
    try:
        raw = "0" if value in (None, "") else value if isinstance(value, (str, int)) and not isinstance(value, bool) else str(value)
        amount = whole(money(raw))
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


def compute_m2(*, federal_taxable_income, entity_type="trust", m2nm_deductions="0",
               lump_sum_capital_gain="0", additions="0", subtractions="0", non_minnesota_income="0",
               esbt_tax="0", niit="0", m1ls_tax="0", m2mt_tax="0", composite_tax="0",
               other_state_credit="0", film_production_credit="0", agricultural_assets_credit="0",
               state_housing_credit="0", short_line_railroad_credit="0",
               manufactured_home_park_credit="0", research_credit_nonrefundable="0",
               other_nonrefundable_credits="0", carryover_credits="0", pte_tax_credit="0",
               mn_withholding="0", estimated_payments="0", historic_structure_credit="0",
               sustainable_aviation_fuel_credit="0", research_credit_refundable="0",
               other_refundable_credits="0", penalty="0", interest="0", additional_est_charge="0",
               apply_to_2026="0", reviewed=False):
    """Minnesota Form M2 lines 1-42 from reviewed whole-dollar entries."""
    require_state_package("MN")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    if entity_type not in ENTRY_CHOICES["entity_type"]:
        raise refuse(FORM, "entity type", f"{FORM}: entity_type must be estate or trust.",
                     "Choose estate or trust.")

    l = {"1": _line("1", federal_taxable_income, signed=True)}
    l["2"] = _line("2", m2nm_deductions)
    l["3"] = _line("3", lump_sum_capital_gain)
    l["4"] = _line("4", additions)
    l["5"] = l["1"] + l["2"] + l["3"] + l["4"]
    l["6"] = _line("6", subtractions)
    l["7"] = _line("7", non_minnesota_income, signed=True)
    l["8"] = l["6"] + l["7"]
    l["9"] = l["5"] - l["8"]
    l["10"] = _tax(l["9"])
    l["11"] = _line("11", esbt_tax)
    l["12"] = _line("12", niit)
    l["13a"] = _line("13a", m1ls_tax)
    l["13b"] = _line("13b", m2mt_tax)
    l["13"] = l["13a"] + l["13b"]
    l["14"] = _line("14", composite_tax)
    l["15"] = l["10"] + l["11"] + l["12"] + l["13"] + l["14"]

    for key, value in (("16", other_state_credit), ("17", film_production_credit),
                       ("18", agricultural_assets_credit), ("19", state_housing_credit),
                       ("20", short_line_railroad_credit), ("21", manufactured_home_park_credit),
                       ("22d", research_credit_nonrefundable), ("23", other_nonrefundable_credits),
                       ("24", carryover_credits)):
        l[key] = _line(key, value)
    l["25"] = sum((l[key] for key in ("16", "17", "18", "19", "20", "21", "22d", "23", "24")), ZERO)
    l["26"] = max(ZERO, l["15"] - l["25"])

    for key, value in (("27", pte_tax_credit), ("28", mn_withholding), ("29", estimated_payments),
                       ("30", historic_structure_credit), ("31", sustainable_aviation_fuel_credit),
                       ("32", research_credit_refundable), ("33", other_refundable_credits)):
        l[key] = _line(key, value)
    l["34"] = sum((l[str(n)] for n in range(27, 34)), ZERO)

    l["35"] = max(ZERO, l["26"] - l["34"])
    l["36"] = _line("36", penalty)
    l["37"] = _line("37", interest)
    l["38"] = _line("38", additional_est_charge)
    if entity_type == "estate" and l["38"] > 0:
        raise refuse(FORM, "38", f"{FORM} line 38 is for trusts only; an estate skips line 38.",
                     "Clear the additional charge for underpaying estimated tax on line 38.")
    charges = l["36"] + l["37"] + l["38"]
    l["39"] = l["35"] + charges if l["35"] > 0 else ZERO
    paid_total = l["26"] + charges
    l["40"] = l["34"] - paid_total if l["34"] > paid_total else ZERO
    carry = _line("41", apply_to_2026)
    if carry > l["40"]:
        raise refuse(FORM, "41", f"{FORM} line 41: the amount applied to 2026 estimated tax cannot be more than the overpayment on line 40.",
                     "Enter no more than line 40, or zero.")
    l["41"] = carry
    l["42"] = l["40"] - l["41"]
    keys = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13a", "13b", "13", "14", "15",
            "16", "17", "18", "19", "20", "21", "22d", "23", "24", "25", "26", "27", "28", "29", "30",
            "31", "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "42")
    return {key: l[key] for key in keys}
