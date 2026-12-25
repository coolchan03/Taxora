"""2025 Excess Net Passive Income Tax Worksheet for Form 1120-S line 23a.

Source: 2025 Instructions for Form 1120-S, Line 23a worksheet. The separate
Reg. 1.1374-1A taxable-income computation (Form 1120 lines 1-28) remains an
explicit caller input; this module does not infer that amount from the S-corp
ordinary income chain.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.source_registry import require_verified
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")


def _amount(label, value):
    if value is None:
        raise refuse('Form 1120S', 'n/a', f"Missing excess net passive income worksheet input: {label}.", f"Missing excess net passive income worksheet input: {label}.")
    return money(value)


def calculate(*, accumulated_e_and_p_at_year_end, gross_receipts,
              passive_investment_income, directly_connected_deductions,
              taxable_income, tax_year=2025):
    """Compute worksheet lines 1-11; return line 11 for Form 1120-S line 23a."""
    if tax_year == 2024:
        from taxora.form1120_year_sources import business_source
        instruction_source = business_source("i1120s", 2024)
        if instruction_source["sha256"] != "9de86b9c588f868cf202515f1674723667dae0db25a28590a3896eb4e343e989":
            raise refuse('Form 1120S', 'n/a', "Unexpected 2024 Form 1120-S instructions source.", "Unexpected 2024 Form 1120-S instructions source.")
        # Business-source dict mimics the attributes read below.
        class _S:
            url = instruction_source["url"]
            sha256 = instruction_source["sha256"]
        instruction_source = _S()
    elif tax_year == 2025:
        instruction_source = require_verified("i1120s", 2025)
    else:
        raise refuse('Form 1120S', 'n/a', "Excess net passive income worksheet supports tax years 2024 and 2025.", "Excess net passive income worksheet supports tax years 2024 and 2025.")
    if type(accumulated_e_and_p_at_year_end) is not bool:
        raise refuse('Form 1120S', 'n/a', "Year-end accumulated E&P status must be explicitly reviewed as True or False.", "Year-end accumulated E&P status must be explicitly reviewed as True or False.")
    line1 = _amount("line 1 gross receipts", gross_receipts)
    line2 = _amount("line 2 passive investment income", passive_investment_income)
    line5 = _amount("line 5 directly connected deductions", directly_connected_deductions)
    line9 = _amount("line 9 taxable income under Reg. 1.1374-1A(d)(1)", taxable_income)
    if min(line1, line2, line5) < ZERO:
        raise refuse('Form 1120S', 'n/a', "Gross receipts, passive income, and connected deductions must be nonnegative.", "Gross receipts, passive income, and connected deductions must be nonnegative.")
    line3 = line1 * Decimal("0.25")
    line4 = max(line2 - line3, ZERO)
    line6 = max(line2 - line5, ZERO)
    line7 = ZERO if line2 == ZERO else line4 / line2
    line8 = line6 * line7
    line10 = max(min(line8, line9), ZERO)
    line11 = (line10 * Decimal("0.21")).quantize(CENT, rounding=ROUND_HALF_UP)
    if not accumulated_e_and_p_at_year_end or line2 <= line3:
        line4 = line8 = line10 = line11 = ZERO
    return {"1": line1, "2": line2, "3": line3, "4": line4, "5": line5,
            "6": line6, "7": line7, "8": line8, "9": line9, "10": line10,
            "11": line11, "line23a": line11, "tax_year": tax_year,
            "triggered": accumulated_e_and_p_at_year_end and line2 > line3,
            "sources": {"instructions": instruction_source.url,
                        "instructions_sha256": instruction_source.sha256}}
