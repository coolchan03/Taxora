"""Oklahoma 2025 resident Form 511: lines 10-14a (deduction, exemptions, taxable income, tax).

Source (pinned in data/ok-2025-sources-sha256.json): 511-Pkt-2025.pdf, the 2025 resident packet.
  Line 10 standard deduction: single or married filing separate $6,350; head of household $9,350;
  married filing joint or qualifying surviving spouse $12,700 (Form 511 line 10; packet page 9 instructions).
  Line 11 = exemptions claimed on page 1 x $1,000. Line 12 = 10 + 11. Line 13 = line 9 - line 12.
  Line 14a: the 2025 Income Tax Table (packet pages 27-38) below $100,000, copied to data/ok-2025-tax-table.json.
  $100,000 or more (page 38 worksheets): $4,562 + 4.75% over $100,000 (single, married separate);
  $4,373 + 4.75% over $100,000 (joint, head of household, qualifying surviving spouse).
  Amounts round to the nearest whole dollar (Form 511).
A negative line 13 is reported as computed and carries no tax. Negative line 9 is refused (by taxora.money).
Refused (ValueError): itemized deductions (Schedule 511-D), out-of-state income on line 4 (Schedule 511-E),
Farm Income Averaging (Form 573), cents, negative exemptions, unreviewed input.
Entered, not computed: line 9 (Oklahoma income after adjustments, from lines 1-8 and Schedules 511-A, B and C) and the
exemption count (including the special and blind exemptions; their eligibility is not checked).
Not built: lines 1-8, 14b, 15-42, Schedules 511-A to 511-I, Form 511-NR.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

STANDARD = {"single": 6350, "mfs": 6350, "hoh": 9350, "mfj": 12700, "qss": 12700}
_SINGLE = ("single", "mfs")
_TABLE = Path(__file__).resolve().parent.parent / "data" / "ok-2025-tax-table.json"


def _whole(label, value):
    amount = value if isinstance(value, Decimal) else money(value)
    if amount != amount.to_integral_value():
        raise refuse('State OK Form511', 'n/a', f"Oklahoma Form 511 {label} must be in whole dollars (the form rounds to the nearest dollar).", f"Oklahoma Form 511 {label} must be in whole dollars (the form rounds to the nearest dollar).")
    return amount


def tax_2025(filing_status, taxable_income):
    """Form 511 line 14a tax on line 13 taxable income."""
    require_state_package("OK")
    if filing_status not in STANDARD:
        raise refuse('State OK Form511', 'n/a', "Oklahoma Form 511 filing status must be single, mfs, mfj, hoh or qss.", "Oklahoma Form 511 filing status must be single, mfs, mfj, hoh or qss.")
    ti = _whole("line 13", taxable_income)
    if ti <= 0:
        return Decimal(0)
    single = filing_status in _SINGLE
    if ti >= 100000:
        base = Decimal(4562 if single else 4373)
        return (base + (ti - 100000) * Decimal("0.0475")).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    rows = json.loads(_TABLE.read_text(encoding="utf-8"))["rows"]
    row = rows[int(ti) // 50]
    return Decimal(row[1] if single else row[2])


def compute_511_tax(*, filing_status, line9_income, exemptions, line4_out_of_state_income="0",
                    itemized=False, farm_income_averaging=False, reviewed=False):
    """Form 511 lines 9-14a for a resident using the standard deduction."""
    require_state_package("OK")
    if not reviewed:
        raise refuse('State OK Form511', 'n/a', "Oklahoma Form 511 input must be reviewed.", "Oklahoma Form 511 input must be reviewed.")
    if filing_status not in STANDARD:
        raise refuse('State OK Form511', 'n/a', "Oklahoma Form 511 filing status must be single, mfs, mfj, hoh or qss.", "Oklahoma Form 511 filing status must be single, mfs, mfj, hoh or qss.")
    if itemized:
        raise refuse('State OK Form511', '10', "Oklahoma Form 511 line 10 itemized deductions (Schedule 511-D) are not built.", "Oklahoma Form 511 line 10 itemized deductions (Schedule 511-D) are not built.")
    if money(line4_out_of_state_income) != 0:
        raise refuse('State OK Form511', '4', "Oklahoma Form 511 line 4 out-of-state income requires Schedule 511-E, which is not built.", "Oklahoma Form 511 line 4 out-of-state income requires Schedule 511-E, which is not built.")
    if farm_income_averaging:
        raise refuse('State OK Form511', '14a', "Oklahoma Form 511 line 14a farm income averaging (Form 573) is not built.", "Oklahoma Form 511 line 14a farm income averaging (Form 573) is not built.")
    if not isinstance(exemptions, int) or isinstance(exemptions, bool) or exemptions < 0:
        raise refuse('State OK Form511', '11', "Oklahoma Form 511 line 11 exemptions must be a whole number, zero or more.", "Oklahoma Form 511 line 11 exemptions must be a whole number, zero or more.")
    line9 = _whole("line 9", line9_income)
    line10 = Decimal(STANDARD[filing_status])
    line11 = Decimal(exemptions * 1000)
    line12 = line10 + line11
    line13 = line9 - line12
    return {"9": line9, "10": line10, "11": line11, "12": line12, "13": line13,
            "14a": tax_2025(filing_status, max(line13, Decimal(0)))}
