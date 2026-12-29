"""Oregon 2025 Form OR-41 (Oregon Fiduciary Income Tax Return): main return lines 1-29 with the Schedule 1 and
Schedule 2 entries they need.

Official pinned sources (references/state-local/US-OR/2025/, SHA-256 in data/or-2025-sources-sha256.json):
  OR41_2025.pdf (150-101-041 Rev. 07-16-25) and OR41_instructions_2025.pdf (150-101-041-1 Rev. 10-15-25).

Rules from the 2025 form and instructions:
  Schedule 1: line 4 = 1 + column A line 3; line 5 = 2 + column B line 3; line 7 = 5 - 6.
  Schedule 2: line 8 = federal income tax subtraction, at most the table amount for federal taxable income
  (Schedule 1 line 2): under $125,000 $8,500; $125,000-$129,999 $6,800; $130,000-$134,999 $5,100;
  $135,000-$139,999 $3,400; $140,000-$144,999 $1,700; $145,000 or more $0; and never more than federal
  Form 1041 line 24 less Schedule G lines 6 and 7. Line 12 = 8+9+10+11; line 18 = 13+14+15+16+17; line 19 is
  the positive difference, added when line 18 is larger and subtracted when line 12 is larger.
  Page 1: line 1 = Schedule 1 line 4; line 2 = federal Schedule B line 15 + Schedule 1 line 6; line 2b = 2+2a;
  line 3 = 2b / 1 as a percentage to four decimals, not above 100; line 4 = Schedule 1 line 7; line 5 = line 19;
  line 5a = 5 x percent on line 3 (but not more than line 2 for a subtraction); line 5b = 5 - 5a; line 6 =
  line 2 plus 5a (addition) or line 2 minus 5a (subtraction).
  Page 2: line 7 = line 4 plus or minus line 5b; line 8 uses the printed 2025 rate schedule (4.75% to $4,400,
  $209 + 6.75% to $11,100, $661 + 8.75% to $125,000, $10,627 + 9.9% over $125,000); line 9 = 9a + 9b; line 11 =
  8+9+10; line 13 = 11-12 (not below 0); line 15 = 13-14 (not below 0); line 21 = 16+17+18+19+20; line 22 =
  15-21 when positive; line 23 = 21-15 when positive; line 26 = 22+24+25; line 27 = line 23. Whole dollars.
Entered, not computed: distribution deduction (federal Form 1041 Schedule B line 15), tax-exempt income (2a),
  other changes, Schedule 2 items, reduced-rate tax 9a/9b, tax adjustments, credits, payments, kicker, penalty
  and interest. Not built here: nonresident and part-year Schedule OR-SCH-P, the NLTCG/PTE worksheets,
  Schedule OR-ASC-FID detail and the kicker donation worksheets.
Refused: unreviewed input, nonresident or part-year returns, negative amounts on lines that cannot be negative,
  a beneficiary share above the distribution deduction for a subtraction, and a kicker donation that conflicts
  with line 19 or line 29.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form OR-41"
FORM_FILE = "OR41_2025.pdf"
FORM_SHA256 = "a081376a8169f85abc203a574662736b887e8dd2cffc3d10919e0cf3de93d6e7"
INSTRUCTIONS_FILE = "OR41_instructions_2025.pdf"
INSTRUCTIONS_SHA256 = "b03a39a8f62b9ab93198a73cbf99db20ab9f4a1cf803c00d6472acc1736b8704"
SOURCES = ("https://www.oregon.gov/dor/forms/FormsPubs/form-or-41_101-041_2025.pdf",
           "https://www.oregon.gov/dor/forms/FormsPubs/form-or-41-instr_101-041-1_2025.pdf")
RATE_TABLE = ((Decimal("4400"), Decimal("0"), Decimal("0.0475")),
              (Decimal("11100"), Decimal("209"), Decimal("0.0675")),
              (Decimal("125000"), Decimal("661"), Decimal("0.0875")),
              (None, Decimal("10627"), Decimal("0.099")))
SUBTRACTION_CAPS = ((Decimal("125000"), Decimal("8500")), (Decimal("130000"), Decimal("6800")),
                    (Decimal("135000"), Decimal("5100")), (Decimal("140000"), Decimal("3400")),
                    (Decimal("145000"), Decimal("1700")))

ENTRY_CAPTIONS = {
    "distributable_net_income": "Schedule 1 line 1: Distributable net income (Form 1041 Schedule B line 7)",
    "fiduciary_taxable_income": "Schedule 1 line 2: Taxable income of fiduciary (Form 1041 line 23)",
    "dni_changes": "Schedule 1 line 3 column A: Other changes to distributable net income (signed)",
    "fiduciary_changes": "Schedule 1 line 3 column B: Other changes to taxable income (signed)",
    "distributed_changes": "Schedule 1 line 6: Changes distributed to beneficiaries",
    "federal_distribution_deduction": "Line 2: Distribution deduction (Form 1041 Schedule B line 15)",
    "tax_exempt_income_deducted": "Line 2a: Tax-exempt income deducted on line 2",
    "federal_income_tax_paid": "Schedule 2 line 8: Federal income tax (Form 1041 line 24 less Schedule G lines 6 and 7)",
    "us_obligation_interest": "Schedule 2 line 9: Interest on U.S. obligations",
    "oregon_refund_in_federal_income": "Schedule 2 line 10: Oregon income tax refund included in federal income",
    "other_subtractions": "Schedule 2 line 11: Other subtractions (Schedule OR-ASC-FID section 2)",
    "oregon_tax_deducted_federal": "Schedule 2 line 13: Oregon income tax deducted on federal Form 1041",
    "other_state_interest": "Schedule 2 line 14: Interest on other states' obligations",
    "depletion_excess": "Schedule 2 line 15: Depletion in excess of adjusted basis",
    "estate_taxes_ird": "Schedule 2 line 16: Estate taxes on income in respect of a decedent",
    "other_additions": "Schedule 2 line 17: Other additions (Schedule OR-ASC-FID section 1)",
    "reduced_rate_tax": "Line 9: Reduced-rate tax amount (check NLTCG and/or PTE source on line 9a/9b)",
    "tax_adjustments": "Line 10: Tax adjustments",
    "standard_credits": "Line 12: Standard credits (Schedule OR-ASC-FID section 3)",
    "carryforward_credits": "Line 14: Carryforward credits (Schedule OR-ASC-FID section 4)",
    "oregon_withholding": "Line 16: Oregon income tax withheld",
    "or18_or19_payments": "Line 17: Payments with OR-18-WC or OR-19",
    "prior_payments": "Line 18: Payments prior to the due date (including extension payments)",
    "oregon_surplus_credit": "Line 19: Oregon surplus credit (kicker)",
    "refundable_credits": "Line 20: Refundable credits (Schedule OR-ASC-FID section 5)",
    "penalty": "Line 24: Penalty for filing or paying late",
    "interest": "Line 25: Interest due with this return",
    "kicker_donated": "Line 29: Kicker amount donated to the State School Fund",
}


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


def _tax(income):
    """2025 Form OR-41 page 3 rate schedule, rounded half up to whole dollars."""
    if income <= 0:
        return ZERO
    for top, base, rate in RATE_TABLE:
        if top is None or income <= top:
            if top == Decimal("4400"):
                return whole(income * rate)
            over = Decimal("4400") if base == Decimal("209") else Decimal("11100") if base == Decimal("661") else Decimal("125000")
            return whole(base + (income - over) * rate)
    return ZERO


def _federal_tax_cap(federal_taxable_income):
    for top, cap in SUBTRACTION_CAPS:
        if federal_taxable_income < top:
            return cap
    return ZERO


def compute_or41(*, distributable_net_income, fiduciary_taxable_income, dni_changes="0",
                 fiduciary_changes="0", distributed_changes="0", federal_distribution_deduction="0",
                 tax_exempt_income_deducted="0", federal_income_tax_paid="0", us_obligation_interest="0",
                 oregon_refund_in_federal_income="0", other_subtractions="0", oregon_tax_deducted_federal="0",
                 other_state_interest="0", depletion_excess="0", estate_taxes_ird="0", other_additions="0",
                 reduced_rate_tax="0", nltcg=False, pte=False, tax_adjustments="0",
                 standard_credits="0", carryforward_credits="0", oregon_withholding="0",
                 or18_or19_payments="0", prior_payments="0", oregon_surplus_credit="0", refundable_credits="0",
                 penalty="0", interest="0", donate_kicker=False, kicker_donated="0",
                 nonresident=False, reviewed=False):
    """Oregon Form OR-41 main return for a resident estate or trust from reviewed whole-dollar entries."""
    require_state_package("OR")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    if nonresident:
        raise refuse(FORM, "C", f"{FORM}: nonresident and part-year trusts need Schedule OR-SCH-P, which is not built.",
                     "Use the resident OR-41 only; compute Schedule OR-SCH-P by hand for a nonresident or part-year trust.")
    s1 = {
        "1": _line("sch1_1", distributable_net_income),
        "2": _line("sch1_2", fiduciary_taxable_income, signed=True),
        "3a": _line("sch1_3a", dni_changes, signed=True),
        "3b": _line("sch1_3b", fiduciary_changes, signed=True),
        "6": _line("sch1_6", distributed_changes),
    }
    if s1["6"] > max(s1["3a"], ZERO):
        raise refuse(FORM, "sch1_6", f"{FORM} Schedule 1 line 6 cannot exceed the positive column A changes on line 3.",
                     "Enter only the distributed part of the column A line 3 changes.")
    s1["4"] = s1["1"] + s1["3a"]
    s1["5"] = s1["2"] + s1["3b"]
    s1["7"] = s1["5"] - s1["6"]
    tax_paid = _line("sch2_8", federal_income_tax_paid)
    cap = _federal_tax_cap(s1["2"])
    s2 = {
        "8": min(cap, tax_paid),
        "9": _line("sch2_9", us_obligation_interest),
        "10": _line("sch2_10", oregon_refund_in_federal_income),
        "11": _line("sch2_11", other_subtractions),
        "13": _line("sch2_13", oregon_tax_deducted_federal),
        "14": _line("sch2_14", other_state_interest),
        "15": _line("sch2_15", depletion_excess),
        "16": _line("sch2_16", estate_taxes_ird),
        "17": _line("sch2_17", other_additions),
    }
    s2["12"] = s2["8"] + s2["9"] + s2["10"] + s2["11"]
    s2["18"] = s2["13"] + s2["14"] + s2["15"] + s2["16"] + s2["17"]
    added = s2["18"] > s2["12"]
    s2["19"] = abs(s2["18"] - s2["12"])
    l = {
        "1": s1["4"],
        "2": _line("2", federal_distribution_deduction) + s1["6"],
        "2a": _line("2a", tax_exempt_income_deducted),
        "4": s1["7"],
        "5": s2["19"],
        "9": _line("9", reduced_rate_tax),
        "10": _line("10", tax_adjustments),
        "12": _line("12", standard_credits),
        "14": _line("14", carryforward_credits),
        "16": _line("16", oregon_withholding),
        "17": _line("17", or18_or19_payments),
        "18": _line("18", prior_payments),
        "19": _line("19", oregon_surplus_credit),
        "20": _line("20", refundable_credits),
        "24": _line("24", penalty),
        "25": _line("25", interest),
        "29": _line("29", kicker_donated),
    }
    l["2b"] = l["2"] + l["2a"]
    if l["2b"] > 0 and l["1"] <= 0:
        raise refuse(FORM, "3", f"{FORM} line 3: the percentage cannot be figured when line 1 is zero or less and line 2b is positive.",
                     "Check line 1 (Schedule 1 revised distributable net income) and line 2b.")
    share = min(l["2b"] / l["1"], Decimal(1)) if l["1"] > 0 else ZERO
    l["3"] = (share * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    l["5a"] = whole(l["5"] * l["3"] / 100)
    if not added and l["5a"] > l["2"]:
        raise refuse(FORM, "5a", f"{FORM} line 5a: for a subtracted adjustment, the beneficiary share cannot be more than line 2.",
                     "Check the Schedule 1 and line 3 percentage; the subtraction share is limited to the distribution deduction.")
    l["5b"] = l["5"] - l["5a"]
    l["6"] = l["2"] + l["5a"] if added else l["2"] - l["5a"]
    l["7"] = l["4"] + l["5b"] if added else l["4"] - l["5b"]
    l["8"] = _tax(l["7"])
    if l["9"] and not (nltcg or pte):
        raise refuse(FORM, "9a", f"{FORM} line 9: check the NLTCG box (9a) or the PTE box (9b) for the reduced-rate tax.",
                     "Tick NLTCG and/or PTE on line 9, or clear the line 9 amount.")
    if not l["9"] and (nltcg or pte):
        raise refuse(FORM, "9", f"{FORM} line 9: enter the reduced-rate tax amount when the NLTCG or PTE box is checked.",
                     "Enter the line 9 reduced-rate tax amount, or clear the source box.")
    l["11"] = l["8"] + l["9"] + l["10"]
    l["13"] = max(ZERO, l["11"] - l["12"])
    l["15"] = max(ZERO, l["13"] - l["14"])
    l["21"] = l["16"] + l["17"] + l["18"] + l["19"] + l["20"]
    l["22"] = max(ZERO, l["15"] - l["21"])
    l["23"] = max(ZERO, l["21"] - l["15"])
    l["26"] = l["22"] + l["24"] + l["25"]
    l["27"] = l["23"]
    if donate_kicker:
        if l["19"] != 0:
            raise refuse(FORM, "19", f"{FORM} line 19: when the whole kicker is donated to the State School Fund, enter 0 on line 19.",
                         "Enter 0 on line 19 and put the kicker amount on line 29, or clear the donation box.")
        if l["29"] <= 0:
            raise refuse(FORM, "29", f"{FORM} line 29: enter the kicker amount donated to the State School Fund.",
                         "Enter the total kicker amount on line 29, or clear the donation box.")
    elif l["29"] != 0:
        raise refuse(FORM, "29", f"{FORM} line 29: enter the kicker donation only when the donation box is checked.",
                     "Tick the donation box or clear line 29.")
    lines = {k: l[k] for k in ("1", "2", "2a", "2b", "3", "4", "5", "5a", "5b", "6", "7", "8", "9", "10",
                               "11", "12", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24",
                               "25", "26", "27", "29")}
    for key, value in (*s1.items(), *s2.items()):
        lines[f"sch1_{key}" if key in s1 else f"sch2_{key}"] = value
    lines["adjustment_added"] = added
    return lines
