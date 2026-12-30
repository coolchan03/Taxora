"""Form 8396 (2025), Mortgage Interest Credit: Part I lines 1-9 and Part II carryforward lines 10-17.

Sources (pinned): f8396--2025, data/irs-v1b-sources-sha256.json.
  line 3 = line 1 x line 2 when the certificate credit rate is 20% or less (cents, ROUND_HALF_UP);
  line 7 = lines 3+4+5+6; line 9 = smaller of line 7 or line 8; line 8 is the Credit Limit Worksheet line 3 amount (entered).
  Part II (only when line 9 < line 7): 10 = 3+4; 11 = 7; 12 = larger of 9 or 10; 13 = 11-12; 14 = smaller of 6 or 13;
  15 = 13-14; 16 = smaller of 5 or 15; 17 = line 3 - line 9, not below zero.
Refused (ValueError): a credit rate above 20% or a reissued certificate (the instructions' line 3 rules are not pinned);
negative amounts; a rate above 100%; an unreviewed input.
Entered, not computed: line 8 (Credit Limit Worksheet, needs the instructions, which are not pinned) and the line 4-6 carryforwards.
The Schedule A mortgage interest deduction must be reduced by line 3; that is a caller responsibility here.
Not built: the Credit Limit Worksheet.

tax_year=2026: f8396--2026.pdf (sha256 03a71f00...). Same lines 1-17; the line 4-6 carryforwards are from 2023, 2024 and 2025.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
CENT = Decimal("0.01")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8396', 'n/a', f"Form 8396 {label} cannot be negative.", f"Form 8396 {label} cannot be negative.")
    return m


def mortgage_interest_credit(*, interest_paid, credit_rate_percent, credit_limit_line8, carry_2022="0", carry_2023="0",
                             carry_2024="0", carry_2025="0", reissued_certificate=False, reviewed=False, tax_year=2025):
    if tax_year not in (2025, 2026):
        raise refuse('Form 8396', 'n/a', "Form 8396 is built for 2025 and 2026.", "Form 8396 is built for 2025 and 2026.")
    if (tax_year == 2025 and _a("carryforward", carry_2025)) or (tax_year == 2026 and _a("carryforward", carry_2022)):
        raise refuse('Form 8396', '4', "Form 8396 lines 4-6 take the three prior years' carryforwards only.", "Form 8396 lines 4-6 take the three prior years' carryforwards only.")
    if tax_year == 2026:
        carry_2022, carry_2023, carry_2024 = carry_2023, carry_2024, carry_2025
    if not reviewed:
        raise refuse('Form 8396', 'n/a', "Form 8396 input must be reviewed.", "Form 8396 input must be reviewed.")
    if reissued_certificate:
        raise refuse('Form 8396', '3', "Form 8396 line 3 for a reissued certificate needs the instructions; not supported.", "Form 8396 line 3 for a reissued certificate needs the instructions; not supported.")
    try:
        rate = Decimal(str(credit_rate_percent))
    except InvalidOperation:
        rate = Decimal("NaN")
    if not rate.is_finite():
        raise refuse('Form 8396', '2', "Form 8396 line 2 rate must be a number.", "Form 8396 line 2 rate must be a number.")
    if rate < 0 or rate > 100:
        raise refuse('Form 8396', '2', "Form 8396 line 2 rate must be between 0 and 100.", "Form 8396 line 2 rate must be between 0 and 100.")
    if rate > 20:
        raise refuse('Form 8396', '3', "Form 8396 line 3 for a rate above 20% needs the instructions; not supported.", "Form 8396 line 3 for a rate above 20% needs the instructions; not supported.")
    l1 = _a("line 1", interest_paid)
    l3 = (l1 * rate / Decimal(100)).quantize(CENT, rounding=ROUND_HALF_UP)
    l4, l5, l6 = _a("line 4", carry_2022), _a("line 5", carry_2023), _a("line 6", carry_2024)
    l7 = l3 + l4 + l5 + l6
    l8 = _a("line 8", credit_limit_line8)
    l9 = min(l7, l8)
    out = {"line1": l1, "line3": l3, "line7": l7, "line8": l8, "line9": l9, "schedule3_line6g": l9,
           "schedule_a_interest_reduction": l3}
    if l9 < l7:
        l10 = l3 + l4
        l12 = max(l9, l10)
        l13 = l7 - l12
        l14 = min(l6, l13)
        l15 = l13 - l14
        l16 = min(l5, l15)
        l17 = max(ZERO, l3 - l9)
        out.update({"line10": l10, "line11": l7, "line12": l12, "line13": l13, "line14": l14, "line15": l15,
                    "line16": l16, "line17": l17})
    return out
