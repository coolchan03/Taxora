"""West Virginia 2025 Form IT-141 (West Virginia Fiduciary Income Tax Return): resident return lines 1-20.

Official pinned sources (references/state-local/US-WV/2025/, SHA-256 in data/wv-2025-sources-sha256.json):
  it141.2025.pdf (IT-141 REV 07/2025) and it141.instructions.2025.pdf (2025 IT-141 Fiduciary Income Tax
  instructions).

Rules from the 2025 IT-141 and instructions:
  Line 1 = federal taxable income (Form 1041 line 23 or Form 1041-QFT line 11). Line 2 = West Virginia
  fiduciary additions (Schedule B line 6). Line 3 = West Virginia fiduciary subtractions (Schedule B line 11).
  Line 4 = line 1 + line 2 - line 3. Line 5 = West Virginia tax from the rate schedule on page 8 of the
  instructions: 2.22% under $10,000; $222 + 2.96% over $10,000 to $25,000; $666 + 3.33% over $25,000 to
  $40,000; $1,165.50 + 4.44% over $40,000 to $60,000; $2,053.50 + 4.82% over $60,000. Line 6 = credits from
  the Tax Credit Recap Schedule (not more than the tax on line 5). Line 7 = line 5 - line 6. Line 8 =
  nonresident beneficiary income subject to tax (Schedule SB column F total). Line 9 = West Virginia income
  tax paid for beneficiaries (Schedule SB column H: 4.82% of column F, computed). Line 10 = lines 7 + 9.
  Line 11 = West Virginia fiduciary income tax withheld. Line 12 = refundable credits (Build WV, motor
  vehicle property, small business). Line 13 = estimated payments and payments with an extension. Line 14 =
  paid with the original return (amended only). Line 15 = overpayment previously refunded or credited
  (amended only). Line 16 = lines 11 + 12 + 13 + 14 - line 15. Line 17 = balance of tax due (line 10 - line
  16 when positive). Line 18 = overpayment (line 16 - line 10 when positive). Line 19 = amount credited to
  next year's tax, not more than line 18. Line 20 = refund (line 18 - line 19). Whole dollars, half-up, like
  the West Virginia IT-140 return. The form prints .00 after every amount box; the rate schedule base amounts
  ($222, $666, $1,165.50, $2,053.50) are applied before the final rounding.
Refused: unreviewed input, nonresident estates and trusts (Schedule NR is not built), bad or negative
  amounts, credits above the tax on line 5, refundable credits above total payments, and a next-year credit
  above the overpayment.
Entered, not computed: Schedule B modification lines (2 and 3), credit recap (6), withholding (11),
  refundable credits (12) and payments (13-15). Not built: Schedule B detail, Schedule NR, Schedule SB
  beneficiary rows, the tax credit recap schedule and QFT returns.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form IT-141"
FORM_FILE = "it141.2025.pdf"
FORM_SHA256 = "2ef257aefffae1c84a4980057da2d8675c415e511c5dbb38bafc27c1bf25ed97"
INSTRUCTIONS_FILE = "it141.instructions.2025.pdf"
INSTRUCTIONS_SHA256 = "504b3c94c1b34db72330f868ab06bbb4a3ec28c2fed08170a1f5ecd477f562d9"
SOURCES = ("https://tax.wv.gov/Documents/PIT/2025/it141.2025.pdf",
           "https://tax.wv.gov/Documents/PIT/2025/it141.instructions.2025.pdf")

RATES = (Decimal("0.0222"), Decimal("0.0296"), Decimal("0.0333"), Decimal("0.0444"), Decimal("0.0482"))
BANDS = ((Decimal("10000"), Decimal("0"), None),
         (Decimal("25000"), Decimal("222.00"), Decimal("10000")),
         (Decimal("40000"), Decimal("666.00"), Decimal("25000")),
         (Decimal("60000"), Decimal("1165.50"), Decimal("40000")),
         (None, Decimal("2053.50"), Decimal("60000")))
BENEFICIARY_RATE = Decimal("0.0482")

ENTRY_CHOICES = {"residency": ("resident", "nonresident")}

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 1: Federal taxable income (Form 1041 line 23 or 1041-QFT line 11)",
    "residency": "Residency (resident or nonresident estate or trust)",
    "additions": "Line 2: West Virginia fiduciary additions (Schedule B line 6)",
    "subtractions": "Line 3: West Virginia fiduciary subtractions (Schedule B line 11)",
    "credits": "Line 6: Credits from the Tax Credit Recap Schedule (page 6, line 25)",
    "nonresident_beneficiary_income": "Line 8: Income subject to tax for beneficiaries (Schedule SB column F total)",
    "west_virginia_withholding": "Line 11: West Virginia fiduciary income tax withheld (K-1 or 1099)",
    "refundable_credits": "Line 12: Refundable credits (Build WV, motor vehicle property, small business)",
    "estimated_payments": "Line 13: Estimated payments and payments with extension of time",
    "paid_with_original": "Line 14: Paid with original return (amended return only)",
    "overpayment_previously_refunded": "Line 15: Overpayment previously refunded or credited (amended return only)",
    "credit_to_next_year": "Line 19: Amount of overpayment to be credited to next year's tax",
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


def rate_schedule_tax(taxable_income):
    """Line 5 tax from the West Virginia rate schedule for resident and nonresident estates and trusts, whole dollars."""
    require_state_package("WV")
    if isinstance(taxable_income, float):
        raise refuse(FORM, "5", f"{FORM} line 5: enter the West Virginia taxable income as an exact amount.",
                     "Type the taxable income on line 4 as a number.")
    try:
        x = whole(taxable_income) if isinstance(taxable_income, Decimal) else whole(money(str(taxable_income)))
    except (ValueError, TypeError, ArithmeticError):
        raise refuse(FORM, "5", f"{FORM} line 5: enter the West Virginia taxable income as a number.",
                     "Type the taxable income on line 4 as a number.") from None
    if x <= 0:
        return ZERO
    for index, (upper, base, over) in enumerate(BANDS):
        if upper is None or x < upper:
            return whole(base + (x if over is None else x - over) * RATES[index])
    raise AssertionError("unreachable")


def compute_it141(*, federal_taxable_income, residency="resident", additions="0", subtractions="0", credits="0",
                  nonresident_beneficiary_income="0", west_virginia_withholding="0", refundable_credits="0",
                  estimated_payments="0", paid_with_original="0", overpayment_previously_refunded="0",
                  credit_to_next_year="0", reviewed=False):
    """West Virginia Form IT-141 resident lines 1-20 from reviewed whole-dollar entries."""
    require_state_package("WV")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    if residency not in ENTRY_CHOICES["residency"]:
        raise refuse(FORM, "Residency", f"{FORM}: residency must be resident or nonresident.",
                     "Choose resident or nonresident.")
    if residency == "nonresident":
        raise refuse(FORM, "Schedule NR", f"{FORM}: nonresident estates and trusts are not supported (Schedule NR is not built).",
                     "Complete the West Virginia nonresident IT-141 by hand with Schedule NR.")
    l = {
        "1": _line("1", federal_taxable_income, signed=True),
        "2": _line("2", additions),
        "3": _line("3", subtractions),
        "6": _line("6", credits),
        "8": _line("8", nonresident_beneficiary_income),
        "11": _line("11", west_virginia_withholding),
        "12": _line("12", refundable_credits),
        "13": _line("13", estimated_payments),
        "14": _line("14", paid_with_original),
        "15": _line("15", overpayment_previously_refunded),
    }
    l["4"] = l["1"] + l["2"] - l["3"]
    l["5"] = rate_schedule_tax(l["4"])
    if l["6"] > l["5"]:
        raise refuse(FORM, "6", f"{FORM} line 6: credits cannot be more than the tax on line 5.",
                     "Reduce the credits and carry any unused credit forward.")
    l["7"] = l["5"] - l["6"]
    l["9"] = whole(l["8"] * BENEFICIARY_RATE)
    l["10"] = l["7"] + l["9"]
    paid = l["11"] + l["12"] + l["13"] + l["14"]
    if l["15"] > paid:
        raise refuse(FORM, "15", f"{FORM} line 15: the overpayment previously refunded cannot be more than lines 11-14.",
                     "Check the original return and the amended payments.")
    l["16"] = paid - l["15"]
    l["17"] = l["10"] - l["16"] if l["10"] > l["16"] else ZERO
    l["18"] = l["16"] - l["10"] if l["16"] > l["10"] else ZERO
    carry = _line("19", credit_to_next_year)
    if carry > l["18"]:
        raise refuse(FORM, "19", f"{FORM} line 19: the amount credited to next year cannot be more than the overpayment on line 18.",
                     "Enter no more than line 18, or zero.")
    l["19"] = carry
    l["20"] = l["18"] - carry
    return {str(n): l[str(n)] for n in range(1, 21)}
