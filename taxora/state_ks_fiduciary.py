"""Kansas 2025 Form K-41 (Kansas Fiduciary Income Tax): resident return lines 1-24 and Part I modifications.

Official pinned sources (references/state-local/US-KS/2025/, SHA-256 in data/ks-2025-sources-sha256.json):
  k-4125.pdf (2025 K-41, K-41 Page 1 140025, Revised 7-25) and k-41inst25.pdf (2025 Fiduciary Income Tax
  Booklet, Rev. 7-25).

Rules from the 2025 K-41 and booklet:
  Part I: 25f = 25a + 25b + 25c + 25d + 25e; 26h = 26a + ... + 26g; 27 = 25f - 26h.
  Page 1: line 2 is the fiduciary's share of the modification (line 27 when there are no distributions, or
  Part II line (j) when there are; a direct line 2 amount is accepted). Line 3 = line 1 plus or minus line 2.
  Line 4 = tax from the tax computation schedule on the form: 5.2% of line 3 up to $23,000; $1,196 plus
  5.58% of the excess over $23,000. Line 5 = 13% of the federal Form 4972 tax on the ordinary income portion
  of a lump-sum distribution (or a direct amount). Line 6 = nonresident beneficiary tax (Part IV column E
  total). Line 7 = 4 + 5 + 6. Line 8 = credit for tax paid to other states (residents only; optional worksheet:
  other state tax paid, limited to Kansas tax x other state taxable income / Kansas taxable income, the ratio
  capped at 100%). Line 9 = other nonrefundable credits. Line 10 = 8 + 9, not more than line 7. Line 11 =
  7 - 10. Lines 12-17 = Kansas withholding, estimated tax paid, paid with Kansas extension, refundable portion
  of credits, K-120S credit and payments remitted with the original amended return. Line 18 = overpayment
  from the original amended return (subtraction). Line 19 = lines 12-17 minus line 18. Line 20 = underpayment
  (11 - 19 when positive). Lines 21-22 = interest and penalty: entered, or computed when whole months are given
  (interest 0.6667% per month; penalty 1% per month, at most 24% of line 20). Line 23 = 20 + 21 + 22.
  Line 24 = refund (19 - 11 when positive). Whole dollars, half-up.
Refused: unreviewed input, nonresident estates and trusts (Parts III and IV are not built), bad or negative
  amounts, credits above total tax, penalty or interest when there is no underpayment, and both a direct
  amount and its supporting details.
Entered, not computed: Part I modification lines, lump-sum tax, nonresident beneficiary tax, lines 9 and
  12-17, amended-return lines 17-18, and Part II beneficiary allocations. Not built: Parts II-IV, K-41V.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form K-41"
FORM_FILE = "k-4125.pdf"
FORM_SHA256 = "c2bb78a8c5ba42ef97015e18a04a63e28296543e54be421170b2d2420ec6f77f"
INSTRUCTIONS_FILE = "k-41inst25.pdf"
INSTRUCTIONS_SHA256 = "97e89e2580e077c2a1487ea07b0f68d2f6cab7b510cb895c26c6c0c309575484"
SOURCES = ("https://ksrevenue.gov/pdf/k-4125.pdf", "https://ksrevenue.gov/pdf/k-41inst25.pdf")

RATE_LOW = Decimal("0.052")
RATE_HIGH = Decimal("0.0558")
LOW_BRACKET = Decimal("23000")
BASE_AT_BRACKET = Decimal("1196")
LUMP_SUM_RATE = Decimal("0.13")
INTEREST_RATE_MONTH = Decimal("0.006667")
PENALTY_RATE_MONTH = Decimal("0.01")
PENALTY_CAP = Decimal("0.24")

ENTRY_CHOICES = {"residency": ("resident", "nonresident")}

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: Federal taxable income (Form 1041 line 23)",
    "residency": "Residency status (resident or nonresident)",
    "modifications": "Line 2: Resident fiduciary's share of Kansas modifications (Part I line 27 or Part II line j; signed)",
    "additions_25a": "Part I line 25a: State and local bond interest (reduced by related expenses)",
    "additions_25b": "Part I line 25b: State or local taxes measured by income deducted on the federal return",
    "additions_25c": "Part I line 25c: Administrative expenses claimed on the Kansas estate tax return",
    "additions_25d": "Part I line 25d: Business interest expense carryforward deduction (IRC 163(j))",
    "additions_25e": "Part I line 25e: Other additions to federal taxable income",
    "subtractions_26a": "Part I line 26a: Interest on U.S. government obligations (reduced by related expenses)",
    "subtractions_26b": "Part I line 26b: State income tax refunds reported as income on the federal return",
    "subtractions_26c": "Part I line 26c: Exempt retirement benefits",
    "subtractions_26d": "Part I line 26d: Global intangible low-taxed income (IRC 951A)",
    "subtractions_26e": "Part I line 26e: Disallowed business interest deduction (IRC 163(j))",
    "subtractions_26f": "Part I line 26f: Disallowed business meal expenses (IRC 274)",
    "subtractions_26g": "Part I line 26g: Other subtractions from federal taxable income",
    "lump_sum_federal_tax": "Line 5 worksheet: Federal Form 4972 tax on the lump-sum distribution (13% is computed)",
    "lump_sum_tax": "Line 5: Kansas tax on lump-sum distributions",
    "nonresident_beneficiary_tax": "Line 6: Nonresident beneficiary tax (Part IV total of column E)",
    "other_state_credit": "Line 8: Credit for taxes paid to other states (entered amount)",
    "other_state_tax_paid": "Line 8 worksheet: Income tax paid to another state",
    "other_state_taxable_income": "Line 8 worksheet: Other state's taxable income",
    "other_nonrefundable_credits": "Line 9: Other nonrefundable credits",
    "kansas_withholding": "Line 12: Kansas income tax withheld",
    "estimated_tax_paid": "Line 13: Kansas estimated tax paid",
    "paid_with_extension": "Line 14: Amount paid with Kansas extension",
    "refundable_credits": "Line 15: Refundable portion of tax credits",
    "k120s_credit": "Line 16: Credit for tax paid on the K-120S (Form K-9)",
    "paid_with_original": "Line 17: Payments remitted with the original amended return",
    "overpayment_original": "Line 18: Overpayment from the original amended return (subtraction)",
    "interest_months": "Line 21: Whole months from the due date (computes 0.6667% per month interest)",
    "penalty_months": "Line 22: Whole months late (computes 1% per month penalty, 24% maximum)",
    "interest": "Line 21: Interest (entered amount)",
    "penalty": "Line 22: Penalty (entered amount)",
    "reviewed": "I reviewed these entries",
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


def _months(label, value):
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        raise refuse(FORM, label, f"{FORM} {label}: enter whole months.",
                     "Type a whole number of months, for example 2.")
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if type(value) is not int or not 0 <= value <= 120:
        raise refuse(FORM, label, f"{FORM} {label}: enter whole months from 0 to 120.",
                     "Type a whole number of months, for example 2.")
    return value


def tax_on_income(taxable_income):
    """Line 4 tax from the K-41 tax computation schedule (5.2% to $23,000; $1,196 + 5.58% above)."""
    require_state_package("KS")
    if isinstance(taxable_income, float):
        raise refuse(FORM, "4", f"{FORM} line 4: enter the Kansas taxable income as an exact amount.",
                     "Type the taxable income on line 3 as a number.")
    try:
        x = whole(taxable_income) if isinstance(taxable_income, Decimal) else whole(money(str(taxable_income)))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(FORM, "4", f"{FORM} line 4: enter the Kansas taxable income as a number.",
                     "Type the taxable income on line 3 as a number.") from None
    if x <= 0:
        return ZERO
    if x <= LOW_BRACKET:
        return whole(x * RATE_LOW)
    return whole(BASE_AT_BRACKET + (x - LOW_BRACKET) * RATE_HIGH)


def compute_k41(*, federal_taxable_income, residency="resident", modifications=None,
                additions_25a="0", additions_25b="0", additions_25c="0", additions_25d="0", additions_25e="0",
                subtractions_26a="0", subtractions_26b="0", subtractions_26c="0", subtractions_26d="0",
                subtractions_26e="0", subtractions_26f="0", subtractions_26g="0",
                lump_sum_federal_tax=None, lump_sum_tax=None, nonresident_beneficiary_tax="0",
                other_state_credit=None, other_state_tax_paid=None, other_state_taxable_income=None,
                other_nonrefundable_credits="0", kansas_withholding="0", estimated_tax_paid="0",
                paid_with_extension="0", refundable_credits="0", k120s_credit="0", paid_with_original="0",
                overpayment_original="0", interest_months=None, penalty_months=None, interest="0", penalty="0",
                reviewed=False):
    """Kansas Form K-41 resident lines 1-24 from reviewed whole-dollar entries."""
    require_state_package("KS")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse(FORM, "Residency", f"{FORM}: residency must be resident or nonresident.",
                     "Choose resident or nonresident.")
    if residency == "nonresident":
        raise refuse(FORM, "Part III", f"{FORM}: nonresident estates and trusts are not supported (Parts III and IV are not built).",
                     "Complete the Kansas nonresident K-41 by hand with Parts III and IV.")

    add = {key: _line(key[-3:], value) for key, value in (
        ("25a", additions_25a), ("25b", additions_25b), ("25c", additions_25c), ("25d", additions_25d), ("25e", additions_25e))}
    sub = {key: _line(key[-3:], value) for key, value in (
        ("26a", subtractions_26a), ("26b", subtractions_26b), ("26c", subtractions_26c), ("26d", subtractions_26d),
        ("26e", subtractions_26e), ("26f", subtractions_26f), ("26g", subtractions_26g))}
    add_total = sum(add.values(), ZERO)
    sub_total = sum(sub.values(), ZERO)
    part1_used = any(v != 0 for v in (*add.values(), *sub.values()))
    if modifications is not None:
        if part1_used:
            raise refuse(FORM, "2", f"{FORM} line 2: give either the direct modification or the Part I lines, not both.",
                         "Clear one entry and reconcile the amounts.")
        l2 = _line("2", modifications, signed=True)
    else:
        l2 = add_total - sub_total

    l = {
        "1": _line("1", federal_taxable_income, signed=True),
        "2": l2,
        "5": ZERO, "6": _line("6", nonresident_beneficiary_tax),
        "9": _line("9", other_nonrefundable_credits),
        "12": _line("12", kansas_withholding),
        "13": _line("13", estimated_tax_paid),
        "14": _line("14", paid_with_extension),
        "15": _line("15", refundable_credits),
        "16": _line("16", k120s_credit),
        "17": _line("17", paid_with_original),
        "18": _line("18", overpayment_original),
    }
    l["3"] = l["1"] + l["2"]
    l["4"] = tax_on_income(l["3"])

    if lump_sum_federal_tax is not None and lump_sum_tax is not None:
        raise refuse(FORM, "5", f"{FORM} line 5: give either the federal lump-sum tax or the direct Kansas tax, not both.",
                     "Keep one entry and clear the other.")
    if lump_sum_federal_tax is not None:
        l["5"] = whole(_line("5", lump_sum_federal_tax) * LUMP_SUM_RATE)
    elif lump_sum_tax is not None:
        l["5"] = _line("5", lump_sum_tax)
    l["7"] = l["4"] + l["5"] + l["6"]

    worksheet_given = other_state_tax_paid is not None or other_state_taxable_income is not None
    if other_state_credit is not None and worksheet_given:
        raise refuse(FORM, "8", f"{FORM} line 8: give either the credit or the other-state worksheet amounts, not both.",
                     "Keep one entry and clear the other.")
    if worksheet_given:
        if other_state_tax_paid is None or other_state_taxable_income is None:
            raise refuse(FORM, "8", f"{FORM} line 8 worksheet: enter both the other state tax paid and the other state's taxable income.",
                         "Fill both worksheet boxes, or enter the line 8 credit directly.")
        paid = _line("8", other_state_tax_paid)
        other_income = _line("8", other_state_taxable_income)
        if l["3"] <= 0:
            raise refuse(FORM, "8", f"{FORM} line 8 worksheet: Kansas taxable income on line 3 must be greater than zero.",
                         "Enter the credit directly if no ratio can be figured.")
        ratio = min(Decimal(1), other_income / l["3"])
        l["8"] = min(paid, whole(l["7"] * ratio))
    else:
        l["8"] = _line("8", other_state_credit)

    l["10"] = l["8"] + l["9"]
    if l["10"] > l["7"]:
        raise refuse(FORM, "10", f"{FORM} line 10: credits cannot be more than the total Kansas tax on line 7.",
                     "Reduce the credits and carry any unused credit forward.")
    l["11"] = l["7"] - l["10"]
    payments = l["12"] + l["13"] + l["14"] + l["15"] + l["16"] + l["17"]
    if l["18"] > payments:
        raise refuse(FORM, "18", f"{FORM} line 18: the original-return overpayment cannot be more than lines 12-17.",
                     "Check the original and amended payment amounts.")
    l["19"] = payments - l["18"]
    l["20"] = l["11"] - l["19"] if l["11"] > l["19"] else ZERO

    if interest_months is not None and interest not in (None, "0", 0, ""):
        raise refuse(FORM, "21", f"{FORM} line 21: give either months or a direct interest amount, not both.",
                     "Clear one entry and reconcile the amounts.")
    if penalty_months is not None and penalty not in (None, "0", 0, ""):
        raise refuse(FORM, "22", f"{FORM} line 22: give either months or a direct penalty amount, not both.",
                     "Clear one entry and reconcile the amounts.")
    im = _months("line 21 interest months", interest_months)
    pm = _months("line 22 penalty months", penalty_months)
    if l["20"] == 0 and ((im or 0) or (pm or 0)):
        raise refuse(FORM, "21", f"{FORM} lines 21-22: interest and penalty apply only when line 11 is greater than line 19.",
                     "Enter zero interest and penalty, or check lines 11 and 19.")
    if im is not None:
        l["21"] = whole(l["20"] * INTEREST_RATE_MONTH * im)
    else:
        l["21"] = _line("21", interest)
    if pm is not None:
        l["22"] = min(whole(l["20"] * PENALTY_RATE_MONTH * pm), whole(l["20"] * PENALTY_CAP))
    else:
        l["22"] = _line("22", penalty)
    if l["20"] == 0 and (l["21"] or l["22"]):
        raise refuse(FORM, "21", f"{FORM} lines 21-22: interest and penalty apply only when line 11 is greater than line 19.",
                     "Enter zero interest and penalty, or check lines 11 and 19.")
    l["23"] = l["20"] + l["21"] + l["22"]
    l["24"] = l["19"] - l["11"] if l["19"] > l["11"] else ZERO
    out = {str(n): l[str(n)] for n in range(1, 25)}
    out.update({key: value for key, value in add.items()})
    out.update({key: value for key, value in sub.items()})
    out["25f"] = add_total
    out["26h"] = sub_total
    out["27"] = add_total - sub_total
    return out
