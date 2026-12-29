"""Kentucky 2025 Form 741 (fiduciary income tax return), pages 1-2 lines 1-27, bounded.

Official pinned sources (references/state-local/US-KY/2025/, SHA-256 in data/ky-2025-sources-sha256.json; revenue.ky.gov):
  741-2025.pdf (42A741 (10-25)) and 741-instructions-2025.pdf.

Rules read from the form and instructions: line 4 = line 2 - line 3; line 5 = 1 + 4; line 8 = 6 - 7; line 9 = 5 - 8;
line 13 = 10 + 11 + 12 (income distribution deduction from Schedule B line 15, pension exclusion from Schedule P, federal
estate tax deduction); line 14 = 9 - 13; line 15 = intangible income attributable to nonresident beneficiaries included
in line 14; line 16 = 14 - 15; line 17(a) = 4% of line 16; line 17(c) = 17(a) + tax from 4972-K, RC-R, DS-R or angel
investor recapture; line 18 nonrefundable credits; line 19 = 17(c) - 18, not below zero; line 20(a)-(c) payments and
20(d) total; line 21 tax due; lines 22(a)-(d) estimated tax penalty, interest, late payment and late filing penalties;
line 23 their total; line 24 amount owed; line 25 overpayment; line 26 credit to 2026 estimated tax; line 27 refund.
Whole dollars, 50 cents and over rounds up. Schedule M and Schedule B themselves are entered as their totals (lines
2, 6, 10), per the return; the fiduciary schedules are not computed here.
Refused: unreviewed input, negative amounts, nonresident intangible income above line 14, credit to 2026 above the
overpayment.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)
RATE = Decimal("0.04")
SOURCES = (
    "https://revenue.ky.gov/Forms/741%20(2025).pdf",
    "https://revenue.ky.gov/Forms/741%20Instructions%20%282025%29.pdf",
)
VERIFICATION = "Official pinned 2025 Kentucky Form 741 and instructions (revenue.ky.gov)."


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, value):
    if value in (None, ""):
        value = "0"
    try:
        m = _w(money(value))
    except Exception:
        raise refuse('State KY 741', 'n/a', f"Kentucky Form 741 {label} must be an amount.", f"Kentucky Form 741 {label} must be an amount.") from None
    if m < 0:
        raise refuse('State KY 741', 'n/a', f"Kentucky Form 741 {label} cannot be negative.", f"Kentucky Form 741 {label} cannot be negative.")
    return m


def compute_741(*, federal_adjusted_total_income="0", additions="0", deductions_allocable_additions="0",
                subtractions="0", deductions_allocable_subtractions="0", income_distribution_deduction="0",
                pension_income_exclusion="0", federal_estate_tax_deduction="0", intangible_income_nonresidents="0",
                other_tax="0", nonrefundable_credits="0", estimated_payments="0", withholding="0",
                nonresident_withholding_pte="0", estimated_tax_penalty="0", interest="0",
                late_payment_penalty="0", late_filing_penalty="0", credit_to_next_year="0", reviewed=False):
    require_state_package("KY")
    if not reviewed:
        raise refuse('State KY 741', 'n/a', "Kentucky Form 741 input must be reviewed.", "Kentucky Form 741 input must be reviewed.")
    l = {
        "1": _a("line 1", federal_adjusted_total_income), "2": _a("line 2", additions),
        "3": _a("line 3", deductions_allocable_additions), "6": _a("line 6", subtractions),
        "7": _a("line 7", deductions_allocable_subtractions),
        "10": _a("line 10", income_distribution_deduction), "11": _a("line 11", pension_income_exclusion),
        "12": _a("line 12", federal_estate_tax_deduction), "15": _a("line 15", intangible_income_nonresidents),
        "17b": _a("line 17(b) other tax", other_tax), "18": _a("line 18", nonrefundable_credits),
        "20a": _a("line 20a", estimated_payments), "20b": _a("line 20b", withholding),
        "20c": _a("line 20c", nonresident_withholding_pte),
        "22a": _a("line 22a", estimated_tax_penalty), "22b": _a("line 22b", interest),
        "22c": _a("line 22c", late_payment_penalty), "22d": _a("line 22d", late_filing_penalty),
        "26": _a("line 26", credit_to_next_year),
    }
    l["4"] = l["2"] - l["3"]
    l["5"] = l["1"] + l["4"]
    l["8"] = l["6"] - l["7"]
    l["9"] = l["5"] - l["8"]
    l["13"] = l["10"] + l["11"] + l["12"]
    l["14"] = l["9"] - l["13"]
    if l["15"] > l["14"]:
        raise refuse('State KY 741', '15', "Kentucky Form 741 line 15 cannot be more than line 14.", "Enter only intangible income included in line 14 that belongs to nonresident beneficiaries.")
    l["16"] = l["14"] - l["15"]
    l["17a"] = _w(max(ZERO, l["16"]) * RATE)
    l["17c"] = l["17a"] + l["17b"]
    l["19"] = max(ZERO, l["17c"] - l["18"])
    l["20d"] = l["20a"] + l["20b"] + l["20c"]
    l["21"] = max(ZERO, l["19"] - l["20d"])
    l["23"] = l["22a"] + l["22b"] + l["22c"] + l["22d"]
    l["24"] = max(ZERO, l["19"] + l["23"] - l["20d"])
    l["25"] = max(ZERO, l["20d"] - l["19"] - l["23"])
    if l["26"] > l["25"]:
        raise refuse('State KY 741', '26', "Kentucky Form 741 line 26 cannot be more than the line 25 overpayment.", "Enter no more than the overpayment, or carry it to line 27.")
    l["27"] = l["25"] - l["26"]
    l["verification"], l["sources"] = VERIFICATION, SOURCES
    return l
