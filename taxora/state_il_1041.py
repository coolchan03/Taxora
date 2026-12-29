"""Illinois 2025 Form IL-1041 (Fiduciary Income and Replacement Tax Return): lines 1-61.

Official pinned sources (references/state-local/US-IL/2025/, SHA-256 in data/il-2025-sources-sha256.json):
  il-1041.pdf (2025 Form IL-1041, R-12/25, 5 pages) and il-1041-instr.pdf (2025 Form IL-1041 Instructions,
  R-07/26, 26 pages).

Rules from the 2025 IL-1041 and instructions:
  Whole dollars, rounded half-up (under 50 cents drops, 50 cents and over rounds up).
  Step 2: line 11 = column B lines 1 + 2 + 3 + 4 + lines 5b through 10b (income or loss). Lines 1-4 carry
  one fiduciary amount; lines 5-10 have a beneficiary column (A) and a fiduciary column (B), and only column
  B enters line 11. Line 1 = federal taxable income (federal Form 1041 line 23); line 2 = federal net
  operating loss deduction (federal Form 1041 line 15b, not negative); line 3 = taxable income of an ESBT;
  line 4 = exemption claimed on federal Form 1041 line 21.
  Step 3: line 12 = line 11; lines 13-24 are subtraction modifications (fiduciary column); line 25 = sum
  of lines 13 through 24; line 26 = line 12 - line 25.
  Step 4: line 27 = line 26 (residents only; nonresidents complete Form IL-1041 Schedule NR); line 28 =
  discharge of indebtedness adjustment; line 29 = 27 + 28; line 30 = Illinois net loss deduction (zero when
  line 29 is zero or negative); line 31 = standard exemption $1,000, $0 when federal adjusted gross income
  under IRC 67(e) is more than $250,000; line 32 = 30 + 31; line 33 = 29 - 32, not below zero.
  Step 5 (trusts only; estates go to Step 6): line 34 = 1.5% of line 33; line 35 = recapture of investment
  credits (Schedule 4255); line 36 = 34 + 35; line 37 = replacement tax credit for income tax paid to
  another state while an Illinois resident; line 38 = investment credits (Form IL-477); line 39 = 37 + 38;
  line 40 = 36 - 39, not below zero.
  Step 6: line 41 = line 33; line 42 = 4.95% of line 41; line 43 = recapture of investment credits; line 44
  = 42 + 43; line 45 = income tax credit for tax paid to another state; line 46 = income tax credits
  (Schedule 1299-D); line 47 = 45 + 46; line 48 = 44 - 47, not below zero.
  Step 7: line 49 = net replacement tax from line 40 (trusts only; 0 for estates); line 50 = net income tax
  from line 48; line 51 = Compassionate Use of Medical Cannabis Program Act surcharge; line 52 = sale of
  assets by gaming licensee surcharge; line 53 = pass-through withholding owed on behalf of members
  (Schedule D, Section A, line 3); line 54 = lines 49 + 50 + 51 + 52 + 53; line 55a-55e = payments (credits
  from previous overpayments, payments made before the return is filed, pass-through withholding reported
  to you, pass-through entity tax credit reported to you, Illinois income tax withheld); line 56 = sum of
  lines 55a through 55e; line 57 = line 56 - line 54 when positive (overpayment); line 58 = amount credited
  forward (not more than line 57); line 59 = line 57 - line 58 (refund); line 61 = line 54 - line 56 when
  positive (tax due).
Refused: unreviewed input, a nonresident (Form IL-1041 Schedule NR is not built), a short tax year (the
  pinned instructions say the $1,000 exemption is prorated by days under 35 ILCS 5/401(b) but do not print
  the formula), bad or negative amounts, a net loss deduction when line 29 is zero or negative, estate
  entries on the trust-only replacement tax lines 35, 37 and 38, and a 2026 credit forward above the
  overpayment.
Not built: beneficiary columns A of lines 5a-10a and 13a-24a, Form IL-1041 Schedule NR, Schedule CR,
Schedule 1299-D, Schedule 4255, Form IL-477, Schedule NLD, Schedule D pass-through withholding detail and
the Schedule K-1-T forms.
Entered, not computed: lines 28, 30, 35, 37, 38, 43, 45, 46, 51, 52, 53, 55a-55e and 58.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form IL-1041"
FORM_FILE = "il-1041.pdf"
FORM_SHA256 = "1bbb73f9129e0f52842ab7802ffaa9b0941d39107abdd5e1e07a54a0639e212e"
INSTRUCTIONS_FILE = "il-1041-instr.pdf"
INSTRUCTIONS_SHA256 = "0584d46922fc0cc3fc560b75ec598af38b8d3b33119abc7af21df519d270a42a"
SOURCES = ("https://tax.illinois.gov/content/dam/soi/en/web/tax/forms/incometax/documents/currentyear/business/fiduciary/il-1041.pdf",
           "https://tax.illinois.gov/content/dam/soi/en/web/tax/forms/incometax/documents/currentyear/business/fiduciary/il-1041-instr.pdf")

RATE = Decimal("0.0495")
REPLACEMENT_RATE = Decimal("0.015")
EXEMPTION = Decimal("1000")
AGI_LIMIT = Decimal("250000")

ENTRY_CHOICES = {"entity_type": ("trust", "estate"), "residency": ("resident", "nonresident")}

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: Federal taxable income (federal Form 1041 line 23; signed)",
    "entity_type": "Fiduciary type (trust or estate)",
    "residency": "Residency (resident or nonresident; nonresident Schedule NR is not built)",
    "federal_agi": "Line 31: Federal adjusted gross income under IRC 67(e) (tests the $250,000 exemption limit)",
    "short_tax_year": "Short tax year (not supported; leave unchecked)",
    "federal_nol_deduction": "Line 2: Federal net operating loss deduction (federal Form 1041 line 15b)",
    "esbt_taxable_income": "Line 3: Taxable income of an electing small business trust (ESBT)",
    "federal_exemption": "Line 4: Exemption claimed on federal Form 1041 line 21",
    "il_tax_deducted": "Line 5: Illinois income, replacement tax and surcharge deducted in arriving at line 1",
    "exempt_interest": "Line 6: State, municipal and other interest income excluded from line 1",
    "special_depreciation_add": "Line 7: Illinois Special Depreciation addition (Form IL-4562)",
    "related_party_expenses_add": "Line 8: Related-Party Expenses addition (Schedule 80/20)",
    "distributive_share_additions": "Line 9: Distributive share of additions (Schedules K-1-P or K-1-T)",
    "other_additions": "Line 10: Other additions (Illinois Schedule M)",
    "valuation_limitation": "Line 13: August 1, 1969 valuation limitation amount (Schedule F)",
    "retirement_plan_payments": "Line 14: Payments from certain retirement plans",
    "us_treasury_interest": "Line 15: Interest income from U.S. Treasury and other exempt federal obligations",
    "retirement_payments_partners": "Line 16: Retirement payments to retired partners",
    "river_edge_dividend": "Line 17: River Edge Redevelopment Zone dividend subtraction",
    "high_impact_dividend": "Line 18: High Impact Business dividend subtraction",
    "job_training_contributions": "Line 19: Contributions to certain job training projects",
    "special_depreciation_sub": "Line 20: Illinois Special Depreciation subtraction (Form IL-4562)",
    "related_party_expenses_sub": "Line 21: Related-Party Expenses subtraction (Schedule 80/20)",
    "distributive_share_subtractions": "Line 22: Distributive share of subtractions (Schedules K-1-P or K-1-T)",
    "esbt_loss_subtraction": "Line 23: ESBT loss amount",
    "other_subtractions": "Line 24: Other subtractions (Illinois Schedule M)",
    "discharge_of_indebtedness": "Line 28: Discharge of indebtedness adjustment (federal Form 982)",
    "il_net_loss_deduction": "Line 30: Illinois net loss deduction (Schedule NLD)",
    "replacement_recapture": "Line 35: Recapture of investment credits (Schedule 4255; trusts only)",
    "replacement_other_state_credit": "Line 37: Replacement tax credit for income tax paid to another state (Schedule CR; trusts only)",
    "replacement_investment_credits": "Line 38: Investment credits (Form IL-477; trusts only)",
    "income_recapture": "Line 43: Recapture of investment credits (Schedule 4255)",
    "income_other_state_credit": "Line 45: Income tax credit for tax paid to another state (Schedule CR)",
    "income_tax_credits": "Line 46: Income tax credits (Schedule 1299-D)",
    "cannabis_surcharge": "Line 51: Compassionate Use of Medical Cannabis Program Act surcharge",
    "gaming_surcharge": "Line 52: Sale of assets by gaming licensee surcharge",
    "pass_through_withholding": "Line 53: Pass-through withholding owed on behalf of members (Schedule D, Section A, line 3)",
    "payments_prior_overpayment": "Line 55a: Credits from previous overpayments",
    "payments_before_filing": "Line 55b: Total payments made before the date this return is filed",
    "pass_through_withholding_reported": "Line 55c: Pass-through withholding reported to you",
    "pte_tax_credit": "Line 55d: Pass-through entity tax credit reported to you",
    "il_withholding": "Line 55e: Illinois income tax withheld",
    "credit_forward": "Line 58: Amount to be credited forward (not more than line 57)",
    "reviewed": "I reviewed these entries",
}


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


def compute_il1041(*, federal_taxable_income, federal_agi=None, entity_type="trust", residency="resident",
                   short_tax_year=False, federal_nol_deduction="0", esbt_taxable_income="0",
                   federal_exemption="0", il_tax_deducted="0", exempt_interest="0",
                   special_depreciation_add="0", related_party_expenses_add="0",
                   distributive_share_additions="0", other_additions="0", valuation_limitation="0",
                   retirement_plan_payments="0", us_treasury_interest="0",
                   retirement_payments_partners="0", river_edge_dividend="0", high_impact_dividend="0",
                   job_training_contributions="0", special_depreciation_sub="0",
                   related_party_expenses_sub="0", distributive_share_subtractions="0",
                   esbt_loss_subtraction="0", other_subtractions="0", discharge_of_indebtedness="0",
                   il_net_loss_deduction="0", replacement_recapture="0",
                   replacement_other_state_credit="0", replacement_investment_credits="0",
                   income_recapture="0", income_other_state_credit="0", income_tax_credits="0",
                   cannabis_surcharge="0", gaming_surcharge="0", pass_through_withholding="0",
                   payments_prior_overpayment="0", payments_before_filing="0",
                   pass_through_withholding_reported="0", pte_tax_credit="0", il_withholding="0",
                   credit_forward="0", reviewed=False):
    """Illinois Form IL-1041 lines 1-61 from reviewed whole-dollar entries (resident trust or estate)."""
    require_state_package("IL")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    if entity_type not in ENTRY_CHOICES["entity_type"]:
        raise refuse(FORM, "entity type", f"{FORM}: entity_type must be trust or estate.",
                     "Choose trust or estate.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse(FORM, "residency", f"{FORM}: residency must be resident or nonresident.",
                     "Choose resident or nonresident.")
    if residency != "resident":
        raise refuse(FORM, "Schedule NR", f"{FORM}: nonresident trusts and estates use Form IL-1041 Schedule NR, which is not built.",
                     "File the resident workpaper only, or use the official IL-1041 and Schedule NR outside Taxora.")
    if type(short_tax_year) is not bool:
        raise refuse(FORM, "short tax year", f"{FORM}: short_tax_year must be true or false.",
                     "Leave the short tax year box unchecked.")
    if short_tax_year:
        raise refuse(FORM, "31", f"{FORM}: a short tax year is not supported; the pinned instructions say the $1,000 exemption is prorated by days under 35 ILCS 5/401(b) but do not print the formula.",
                     "Compute the short-year exemption from the Illinois statute, or use a full 12-month return.")
    if federal_agi in (None, ""):
        raise refuse(FORM, "31", f"{FORM} line 31: enter federal adjusted gross income under IRC 67(e) to test the $250,000 exemption limit.",
                     "Enter federal AGI on line 31's facts box (federal_agi).")

    l = {"1": _line("1", federal_taxable_income, signed=True)}
    l["2"] = _line("2", federal_nol_deduction)
    l["3"] = _line("3", esbt_taxable_income)
    l["4"] = _line("4", federal_exemption)
    for key, value in (("5", il_tax_deducted), ("6", exempt_interest), ("7", special_depreciation_add),
                       ("8", related_party_expenses_add), ("9", distributive_share_additions),
                       ("10", other_additions)):
        l[key] = _line(key, value)
    l["11"] = sum((l[str(n)] for n in range(1, 11)), ZERO)
    l["12"] = l["11"]
    for key, value in (("13", valuation_limitation), ("14", retirement_plan_payments),
                       ("15", us_treasury_interest), ("16", retirement_payments_partners),
                       ("17", river_edge_dividend), ("18", high_impact_dividend),
                       ("19", job_training_contributions), ("20", special_depreciation_sub),
                       ("21", related_party_expenses_sub), ("22", distributive_share_subtractions),
                       ("23", esbt_loss_subtraction), ("24", other_subtractions)):
        l[key] = _line(key, value)
    l["25"] = sum((l[str(n)] for n in range(13, 25)), ZERO)
    l["26"] = l["12"] - l["25"]

    l["27"] = l["26"]
    l["28"] = _line("28", discharge_of_indebtedness)
    l["29"] = l["27"] + l["28"]
    l["30"] = _line("30", il_net_loss_deduction)
    if l["30"] > 0 and l["29"] <= 0:
        raise refuse(FORM, "30", f"{FORM} line 30: enter zero when line 29 is zero or negative.",
                     "Clear the Illinois net loss deduction on line 30.")
    agi = _line("31 federal AGI", federal_agi, signed=True)
    exemption = ZERO if agi > AGI_LIMIT else EXEMPTION
    l["31"] = exemption
    l["32"] = l["30"] + l["31"]
    l["33"] = max(ZERO, l["29"] - l["32"])

    trust = entity_type == "trust"
    for name, value in (("35", replacement_recapture), ("37", replacement_other_state_credit),
                        ("38", replacement_investment_credits)):
        if not trust and _line(name, value) != 0:
            raise refuse(FORM, name, f"{FORM} line {name}: Step 5 replacement tax lines are for trusts only; an estate enters zero.",
                         "Clear the trust-only replacement tax amount.")
    if trust:
        l["34"] = whole(l["33"] * REPLACEMENT_RATE)
        l["35"] = _line("35", replacement_recapture)
        l["36"] = l["34"] + l["35"]
        l["37"] = _line("37", replacement_other_state_credit)
        l["38"] = _line("38", replacement_investment_credits)
        l["39"] = l["37"] + l["38"]
        l["40"] = max(ZERO, l["36"] - l["39"])
    else:
        for key in ("34", "35", "36", "37", "38", "39", "40"):
            l[key] = ZERO

    l["41"] = l["33"]
    l["42"] = whole(l["41"] * RATE)
    l["43"] = _line("43", income_recapture)
    l["44"] = l["42"] + l["43"]
    l["45"] = _line("45", income_other_state_credit)
    l["46"] = _line("46", income_tax_credits)
    l["47"] = l["45"] + l["46"]
    l["48"] = max(ZERO, l["44"] - l["47"])

    l["49"] = l["40"] if trust else ZERO
    l["50"] = l["48"]
    l["51"] = _line("51", cannabis_surcharge)
    l["52"] = _line("52", gaming_surcharge)
    l["53"] = _line("53", pass_through_withholding)
    l["54"] = l["49"] + l["50"] + l["51"] + l["52"] + l["53"]
    for key, value in (("55a", payments_prior_overpayment), ("55b", payments_before_filing),
                       ("55c", pass_through_withholding_reported), ("55d", pte_tax_credit),
                       ("55e", il_withholding)):
        l[key] = _line(key, value)
    l["56"] = sum((l[key] for key in ("55a", "55b", "55c", "55d", "55e")), ZERO)
    l["57"] = max(ZERO, l["56"] - l["54"])
    carry = _line("58", credit_forward)
    if carry > l["57"]:
        raise refuse(FORM, "58", f"{FORM} line 58: the amount credited forward cannot be more than the overpayment on line 57.",
                     "Enter no more than the overpayment on line 57.")
    l["58"] = carry
    l["59"] = l["57"] - l["58"]
    l["61"] = max(ZERO, l["54"] - l["56"])
    for n in (*range(5, 11), *range(13, 25)):
        l[f"{n}b"] = l[str(n)]
    return {key: l[key] for key in ("1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "5b", "6b", "7b", "8b", "9b", "10b", "11", "12",
                                    "13b", "14b", "15b", "16b", "17b", "18b", "19b", "20b", "21b", "22b", "23b", "24b",
                                    "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24",
                                    "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36",
                                    "37", "38", "39", "40", "41", "42", "43", "44", "45", "46", "47", "48",
                                    "49", "50", "51", "52", "53", "54", "55a", "55b", "55c", "55d", "55e",
                                    "56", "57", "58", "59", "61")}
