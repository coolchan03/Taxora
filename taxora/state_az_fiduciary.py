"""Arizona 2025 Form 141AZ (Arizona Fiduciary Income Tax Return): page 1, lines 7-31.

Official pinned sources (references/state-local/US-AZ/2025/, SHA-256 in data/az-2025-sources-sha256.json):
  141AZ_2025.pdf (ADOR 10584 (25)) and 141AZ_instructions_2025.pdf.

Rules from the 2025 form and instructions: all dollar amounts are rounded to the nearest whole dollar.
  Line 7 = federal taxable income (Form 1041) for a resident estate or trust. Line 8 = net fiduciary adjustment from
  Schedule B line B11 (signed). Line 9 = part allocated to beneficiaries (Schedule C line C15; signed like line 8).
  Lines 10a/10b split the fiduciary's part of the adjustment into a positive addition (10a) or a negative subtraction
  (10b, positive number). Line 11 = 7 + 10a - 10b. Line 13 = 11 + 12a + 12b. Line 15c = 15a - 15b; line 15e = 25%
  of line 15d. Line 16 = 13 - 14a - 14b - 15e, not below zero; line 17 = 2.5% of line 16. Line 20 = 17 - 18 - 19,
  not below zero. Lines 21a-27 total payments (21c = 21a + 21b; 25 = 21c + 22 + 23 + 24; 27 = 25 - 26). Lines 28
  and 29 are the balance due or refund; line 31 = 29 - 30.
Entered: credits (18, 19), estimated payments and claim of right (21a, 21b), extension payment (22), withholding
  (23), prior payments/refund on an amended return (24, 26) and the amount applied to 2026 (30).
Not built here: Schedule A and Schedule D for nonresidents, Schedules B and C amounts for a full allocation
  schedule, Schedule K-1, and the worksheet behind lines 15a-15d.
Refused: unreviewed input, a grantor trust (reports on the grantor's return), nonresident estates and trusts
  (Schedule A is not built), and inconsistent adjustment or payment amounts.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form 141AZ"
FORM_FILE = "141AZ_2025.pdf"
FORM_SHA256 = "15499ded1fae32591463c8171d30100b6497c9885d34029d398dfc10b267efe1"
INSTRUCTIONS_FILE = "141AZ_instructions_2025.pdf"
INSTRUCTIONS_SHA256 = "1a3007ee2a0686a695a6bde3582e9512cb987538dd64491cf04f5218becddeda"
SOURCES = ("https://azdor.gov/sites/default/files/document/FORMS_FIDUCIARY_2025_141AZ_f.pdf",
           "https://azdor.gov/sites/default/files/document/FORMS_FIDUCIARY_2025_141AZ_i.pdf")
RATE = Decimal("0.025")

ENTRY_CAPTIONS = {
    "federal_taxable_income": "Line 7: Federal taxable income",
    "fiduciary_adjustment": "Line 8: Net fiduciary adjustment (signed)",
    "beneficiary_adjustment_share": "Line 9: Net fiduciary adjustment allocated to beneficiaries (signed)",
    "esbt_income": "Line 12a: Electing Small Business Trust (ESBT) income",
    "legal_tender_loss": "Line 12b: Undistributed net capital loss from legal tender exchange",
    "qsb_gain_subtraction": "Line 14a: Qualified small business gain subtraction",
    "legal_tender_gain_subtraction": "Line 14b: Net capital gain from legal tender exchange subtraction",
    "total_net_capital_gain": "Line 15a: Total net capital gain or (loss)",
    "net_short_term_capital_gain": "Line 15b: Net short-term capital gain or (loss)",
    "net_lt_gain_after_2011": "Line 15d: Net long-term capital gain on assets acquired after 2011",
    "credit_other_states": "Line 18: Credit for taxes paid to other states or countries",
    "credit_entity_tax": "Line 19: Credit for entity-level income tax",
    "estimated_payments": "Line 21a: Arizona estimated tax payments",
    "claim_of_right": "Line 21b: Claim of right",
    "extension_payment": "Line 22: Payment with extension (Form 141AZ EXT)",
    "arizona_withholding": "Line 23: Arizona income tax withheld",
    "prior_payments_amended": "Line 24: Payments with original return or after filing (amended)",
    "prior_refund_amended": "Line 26: Refund from original return (amended)",
    "apply_to_2026": "Line 30: Amount applied to 2026 estimated tax",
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


def compute_141az(*, federal_taxable_income, fiduciary_adjustment="0", beneficiary_adjustment_share="0",
                  esbt_income="0", legal_tender_loss="0", qsb_gain_subtraction="0",
                  legal_tender_gain_subtraction="0", total_net_capital_gain="0", net_short_term_capital_gain="0",
                  net_lt_gain_after_2011="0", credit_other_states="0", credit_entity_tax="0",
                  estimated_payments="0", claim_of_right="0", extension_payment="0", arizona_withholding="0",
                  prior_payments_amended="0", prior_refund_amended="0", apply_to_2026="0",
                  nonresident=False, grantor_trust=False, reviewed=False):
    """Arizona Form 141AZ page 1 (resident estate or trust) from reviewed whole-dollar entries."""
    require_state_package("AZ")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the federal Form 1041 figures and tick Reviewed.")
    if grantor_trust:
        raise refuse(FORM, "6C", f"{FORM}: a grantor trust reports its income on the grantor's return, not on Form 141AZ.",
                     "Use the grantor's own Arizona return; do not file Form 141AZ for a grantor trust.")
    if nonresident:
        raise refuse(FORM, "5b", f"{FORM}: nonresident estates and trusts need Schedule A (Arizona source income), which is not built.",
                     "Use the resident Form 141AZ only; prepare Schedule A and Schedule D by hand for a nonresident.")
    l = {
        "7": _line("7", federal_taxable_income, signed=True),
        "8": _line("8", fiduciary_adjustment, signed=True),
        "9": _line("9", beneficiary_adjustment_share, signed=True),
        "12a": _line("12a", esbt_income),
        "12b": _line("12b", legal_tender_loss),
        "14a": _line("14a", qsb_gain_subtraction),
        "14b": _line("14b", legal_tender_gain_subtraction),
        "15a": _line("15a", total_net_capital_gain, signed=True),
        "15b": _line("15b", net_short_term_capital_gain, signed=True),
        "18": _line("18", credit_other_states),
        "19": _line("19", credit_entity_tax),
        "21a": _line("21a", estimated_payments),
        "21b": _line("21b", claim_of_right),
        "22": _line("22", extension_payment),
        "23": _line("23", arizona_withholding),
        "24": _line("24", prior_payments_amended),
        "26": _line("26", prior_refund_amended),
        "30": _line("30", apply_to_2026),
    }
    adjustment, share = l["8"], l["9"]
    if adjustment >= 0 and not 0 <= share <= adjustment:
        raise refuse(FORM, "9", f"{FORM} line 9: for a positive line 8, the beneficiary share must be between 0 and line 8.",
                     "Enter the Schedule C line C15 share, zero or more and no more than line 8.")
    if adjustment < 0 and not adjustment <= share <= 0:
        raise refuse(FORM, "9", f"{FORM} line 9: for a negative line 8, the beneficiary share must be between line 8 and 0.",
                     "Enter the Schedule C line C15 share with the same negative sign, no larger than line 8.")
    fiduciary = adjustment - share
    l["10a"], l["10b"] = max(fiduciary, ZERO), max(-fiduciary, ZERO)
    l["11"] = l["7"] + l["10a"] - l["10b"]
    l["13"] = l["11"] + l["12a"] + l["12b"]
    l["15c"] = l["15a"] - l["15b"]
    l["15d"] = _line("15d", net_lt_gain_after_2011)
    if l["15d"] > max(l["15c"], ZERO):
        raise refuse(FORM, "15d", f"{FORM} line 15d cannot exceed the net long-term capital gain on line 15c.",
                     "Enter only long-term gain on assets acquired after December 31, 2011, up to line 15c.")
    l["15e"] = whole(l["15d"] * Decimal("0.25"))
    l["16"] = max(ZERO, l["13"] - l["14a"] - l["14b"] - l["15e"])
    l["17"] = whole(l["16"] * RATE)
    l["20"] = max(ZERO, l["17"] - l["18"] - l["19"])
    l["21c"] = l["21a"] + l["21b"]
    l["25"] = l["21c"] + l["22"] + l["23"] + l["24"]
    if l["26"] > l["25"]:
        raise refuse(FORM, "26", f"{FORM} line 26: the refund from the original return cannot be more than the payments on lines 21c through 24.",
                     "Check the amended-return refund and the payments already made.")
    l["27"] = l["25"] - l["26"]
    l["28"] = max(ZERO, l["20"] - l["27"])
    l["29"] = max(ZERO, l["27"] - l["20"])
    if l["30"] > l["29"]:
        raise refuse(FORM, "30", f"{FORM} line 30: the amount applied to 2026 cannot be more than the refund on line 29.",
                     "Enter no more than line 29, or zero.")
    l["31"] = l["29"] - l["30"]
    return {name: l[name] for name in (
        "7", "8", "9", "10a", "10b", "11", "12a", "12b", "13", "14a", "14b", "15a", "15b", "15c", "15d", "15e",
        "16", "17", "18", "19", "20", "21a", "21b", "21c", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31")}
