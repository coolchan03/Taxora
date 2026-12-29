"""Mississippi 2025 Form 83-105 lines 1-22 corporate tax and settlement.

Form 83-110 capital, Form 83-401 credits, Form 83-305 estimated-tax amounts and
late charges are explicit inputs; their eligibility/workpapers are not inferred.
All printed money amounts follow Mississippi's nearest-dollar rule.
"""
from taxora.diagnostics import DiagnosticError
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.state_ms_corporate import corporate_income_tax_2025, franchise_tax_2025
from taxora.state_ms_franchise_capital import compute_83_110
from taxora.release_scope import require_state_package

DOLLAR = Decimal("1")
ZERO = Decimal("0")
FORM_SHA256 = "67930e5e06c9f4d82fbbf0be76b29d237cc0dcef9557120b9105f83067ba94bc"
INSTRUCTIONS_SHA256 = "319588af52ce61eb602d224ad9b1fb19ea7569e42149d3e86b03b19818b08a5b"


class MississippiCorporateReturnError(DiagnosticError):
    default_form = 'Mississippi Form 83-105'
    default_fix = 'Supply the Mississippi Form 83-105 input named in the message, then recalculate.'
    pass


def _dollar(value, label):
    if value is None:
        raise MississippiCorporateReturnError(f"Missing Mississippi Form 83-105 input: {label}.")
    try:
        amount = money(str(value))
    except ValueError as exc:
        raise MississippiCorporateReturnError(f"Invalid Form 83-105 {label}: {exc}") from None
    if amount < ZERO:
        raise MississippiCorporateReturnError(f"Form 83-105 {label} cannot be negative.")
    return amount.quantize(DOLLAR, rounding=ROUND_HALF_UP)


def compute_83_105(*, franchise_capital_inputs=None, franchise_credit=None,
                   ms_net_taxable_income=None, income_tax_credit=None,
                   prior_year_overpayment=None, estimated_and_extension_payments=None,
                   electing_pte_tax_credit=None, underpayment_interest_penalty=None,
                   late_payment_interest=None, late_payment_penalty=None, late_filing_penalty=None,
                   overpayment_to_next_year=None):
    """Compute 2025 printed Form 83-105 lines 1-22.

    Franchise capital is recomputed from reviewed Form 83-110 inputs; credits are
    inputs from their Mississippi source schedules. Line 15 is the reviewed Form 83-305 result. Late charges are
    explicit, reviewed amounts; this routine only carries them through settlement.
    """
    require_state_package("MS")
    if type(franchise_capital_inputs) is not dict:
        raise MississippiCorporateReturnError("Reviewed Form 83-110 inputs are required to compute Form 83-105 line 1.")
    try:
        capital_result = compute_83_110(**franchise_capital_inputs)
    except (KeyError, TypeError, ValueError) as exc:
        raise MississippiCorporateReturnError(f"Invalid Form 83-110 inputs: {exc}") from None
    line1 = capital_result["taxable_capital"]
    line2 = franchise_tax_2025(line1).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    line3 = _dollar(franchise_credit, "line 3 franchise tax credit")
    line4 = max(line2 - line3, ZERO)

    line5 = _dollar(ms_net_taxable_income, "line 5 Mississippi net taxable income")
    line6 = corporate_income_tax_2025(line5).quantize(DOLLAR, rounding=ROUND_HALF_UP)
    line7 = _dollar(income_tax_credit, "line 7 income tax credits")
    line8 = max(line6 - line7, ZERO)
    line9 = line4 + line8

    line10 = _dollar(prior_year_overpayment, "line 10 prior-year overpayment")
    line11 = _dollar(estimated_and_extension_payments, "line 11 estimated and extension payments")
    line12 = _dollar(electing_pte_tax_credit, "line 12 electing pass-through entity tax credit")
    line13 = line10 + line11 + line12
    line14 = line9 - line13

    line15 = _dollar(underpayment_interest_penalty, "line 15 Form 83-305 interest and penalty")
    line16 = _dollar(late_payment_interest, "line 16 late-payment interest")
    line17 = _dollar(late_payment_penalty, "line 17 late-payment penalty")
    line18 = _dollar(late_filing_penalty, "line 18 late-filing penalty")
    line19 = (line14 + line15 + line16 + line17 + line18) if line9 > line13 else ZERO
    line20 = (line13 - line9 - line15) if line13 > line9 + line15 else ZERO
    line21 = _dollar(overpayment_to_next_year, "line 21 overpayment credited to next year")
    if line21 > line20:
        raise MississippiCorporateReturnError("Form 83-105 line 21 cannot exceed line 20 overpayment.")
    line22 = line20 - line21

    lines = {str(i): v for i, v in enumerate((None, line1, line2, line3, line4,
             line5, line6, line7, line8, line9, line10, line11, line12, line13,
             line14, line15, line16, line17, line18, line19, line20, line21, line22)) if i}
    return {
        "form": "Mississippi Form 83-105",
        "tax_year": 2025,
        "lines": lines,
        "supporting_schedules": {"83-110": capital_result},
        "source_hashes": {"form_83_105_2025": FORM_SHA256,
                          "form_83_110_2025": capital_result["source_hashes"]["form_83_110_2025"],
                          "instructions_83_100_2025": INSTRUCTIONS_SHA256},
    }
