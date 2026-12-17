"""Form 8859 (2025), District of Columbia First-Time Homebuyer Credit: carryforward lines 1-4 and the Tax Liability Limit Worksheet.

Sources (pinned): f8859--2025, data/irs-v1b-sources-sha256.json.
  worksheet: 1 = tax before credits (Form 1040 line 18); 2 = total of the listed credits/adjustments taken on the 2025 return
  (entered as one total); 3 = line 1 - line 2, not below zero -> Form 8859 line 2.
  line 3 = smaller of line 1 or line 2 (-> Schedule 3 line 6h); line 4 = line 1 - line 3 (carryforward to 2026).
Refused (ValueError): negative amounts; an unreviewed input.
Only a carryforward of a prior-year credit can be claimed, so line 1 must come from the 2024 Form 8859 line 4 (entered).
Entered, not computed: the worksheet line 2 total (credits from other forms).
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 8859 {label} cannot be negative.")
    return m


def dc_homebuyer_credit(*, carryforward_from_2024, tax_before_credits, other_credits_total="0", reviewed=False):
    if not reviewed:
        raise ValueError("Form 8859 input must be reviewed.")
    l1 = _a("line 1", carryforward_from_2024)
    w1 = _a("worksheet line 1", tax_before_credits)
    w2 = _a("worksheet line 2", other_credits_total)
    l2 = max(ZERO, w1 - w2)
    l3 = min(l1, l2)
    return {"line1": l1, "line2": l2, "line3": l3, "schedule3_line6h": l3, "line4": l1 - l3}
