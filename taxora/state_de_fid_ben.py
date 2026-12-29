"""Delaware 2025 Form FID-BEN (Beneficiary's Information): lines 1-16.

Official pinned sources (references/state-local/US-DE/2025/, SHA-256 in data/de-2025-sources-sha256.json):
  FID-BEN_2025.pdf (Revision 20250808, DFFIDBEN2025019999V1, one page) and FID-TAX_2025_Instructions.pdf
  (Form FID-BEN instructions, page 3).

The fiduciary completes one Form FID-BEN for each beneficiary. The form has no computed totals; its lines
are the beneficiary's share of federal distributable net income (line 1), additions and subtractions
(lines 2-3), the non-resident beneficiary's share of income allocable to Delaware (lines 4-11: net
business income, capital gain or loss, other gain or loss, net partnership income, net estate and trust
income, net rent and royalty income, net S-corporation income, net farm income), and credits, estimated
payments, other payments and previous refunds made on the beneficiary's behalf (lines 12-16).
Lines 4-11 may be losses (signed amounts); lines 2, 3 and 12-16 cannot be negative. `delaware_source_total`
is the sum of lines 4-11, a helper for the beneficiary's PIT-NON; it is not a printed line on FID-BEN.
Not computed: the source allocation itself (the fiduciary enters each beneficiary's Delaware-source share).

Refused: unreviewed input and bad or negative amounts.
"""
from decimal import Decimal

from taxora._state_lines import ZERO, whole
from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

FORM = "Form FID-BEN"
FORM_FILE = "FID-BEN_2025.pdf"
FORM_SHA256 = "bda4fcfb0eecb75522345e4a5de8518f465575fad4c1b11abc9f6545a01b14ba"
INSTRUCTIONS_FILE = "FID-TAX_2025_Instructions.pdf"
INSTRUCTIONS_SHA256 = "b3bb45f6f901566ca584d816c55d211286984521ebd0f794564d78f777b715a0"
SOURCES = ("https://revenuefiles.delaware.gov/2025/PITForms_Instructions/FID-BEN_2025-01_PaperInteractiveIPM.pdf",
           "https://revenuefiles.delaware.gov/2025/PITForms_Instructions/Instructions/FID-TAX_2025-01_Instructions.pdf")

ENTRY_CAPTIONS = {
    "federal_dni": "Line 1: Beneficiary's federal distributable net income",
    "additions": "Line 2: Beneficiary's share of additions",
    "subtractions": "Line 3: Beneficiary's share of subtractions",
    "net_business_income": "Line 4: Net business income allocable to Delaware",
    "capital_gain": "Line 5: Capital gain (loss) allocable to Delaware",
    "other_gain": "Line 6: Other gain (loss) allocable to Delaware",
    "partnership_income": "Line 7: Net partnership income allocable to Delaware",
    "estate_trust_income": "Line 8: Net estate and trust income allocable to Delaware",
    "rent_royalty_income": "Line 9: Net rent and royalty income allocable to Delaware",
    "s_corp_income": "Line 10: Net S-corporation income allocable to Delaware",
    "farm_income": "Line 11: Net farm income allocable to Delaware",
    "nonrefundable_credits": "Line 12: Approved non-refundable tax credits from the fiduciary",
    "refundable_credits": "Line 13: Approved refundable income tax credits from the fiduciary",
    "estimated_payments": "Line 14: Estimated tax paid and payments with extensions made for the beneficiary",
    "other_payments": "Line 15: Other payments made on behalf of the beneficiary",
    "previous_refunds": "Line 16: Previous refunds from an original return issued on behalf of the beneficiary",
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


def compute_fid_ben(*, federal_dni="0", additions="0", subtractions="0", net_business_income="0",
                    capital_gain="0", other_gain="0", partnership_income="0", estate_trust_income="0",
                    rent_royalty_income="0", s_corp_income="0", farm_income="0",
                    nonrefundable_credits="0", refundable_credits="0", estimated_payments="0",
                    other_payments="0", previous_refunds="0", reviewed=False):
    """Delaware Form FID-BEN lines 1-16 from reviewed whole-dollar entries."""
    require_state_package("DE")
    if not reviewed:
        raise refuse(FORM, "n/a", f"{FORM}: mark the input reviewed before calculating.",
                     "Review the beneficiary's federal Schedule K-1 figures and tick Reviewed.")
    l = {
        "1": _line("1", federal_dni, signed=True),
        "2": _line("2", additions),
        "3": _line("3", subtractions),
        "4": _line("4", net_business_income, signed=True),
        "5": _line("5", capital_gain, signed=True),
        "6": _line("6", other_gain, signed=True),
        "7": _line("7", partnership_income, signed=True),
        "8": _line("8", estate_trust_income, signed=True),
        "9": _line("9", rent_royalty_income, signed=True),
        "10": _line("10", s_corp_income, signed=True),
        "11": _line("11", farm_income, signed=True),
        "12": _line("12", nonrefundable_credits),
        "13": _line("13", refundable_credits),
        "14": _line("14", estimated_payments),
        "15": _line("15", other_payments),
        "16": _line("16", previous_refunds),
    }
    out = {str(n): l[str(n)] for n in range(1, 17)}
    out["delaware_source_total"] = sum((l[str(n)] for n in range(4, 12)), ZERO)
    return out
