"""Form 8859 (2025), District of Columbia First-Time Homebuyer Credit: carryforward lines 1-4 and the Tax Liability Limit Worksheet.

Sources (pinned): f8859--2025, data/irs-v1b-sources-sha256.json.
  worksheet: 1 = tax before credits (Form 1040 line 18); 2 = total of the listed credits/adjustments taken on the 2025 return
  (entered as one total); 3 = line 1 - line 2, not below zero -> Form 8859 line 2.
  line 3 = smaller of line 1 or line 2 (-> Schedule 3 line 6h); line 4 = line 1 - line 3 (carryforward to 2026).
Refused (ValueError): negative amounts; an unreviewed input.
Only a carryforward of a prior-year credit can be claimed, so line 1 must come from the 2024 Form 8859 line 4 (entered).
Entered, not computed: the worksheet line 2 total (credits from other forms).

tax_year=2026: f8859--2026.pdf (sha256 b8029c51...). Same lines 1-4; line 1 is the 2025 Form 8859 line 4 and line 4 carries to 2027.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise refuse('Form 8859', 'n/a', f"Form 8859 {label} cannot be negative.", f"Form 8859 {label} cannot be negative.")
    return m


def dc_homebuyer_credit(*, tax_before_credits, carryforward_from_2024=None, carryforward_from_2025=None,
                        other_credits_total="0", reviewed=False, tax_year=2025):
    if tax_year not in (2025, 2026):
        raise refuse('Form 8859', 'n/a', "Form 8859 is built for 2025 and 2026.", "Form 8859 is built for 2025 and 2026.")
    prior = carryforward_from_2024 if tax_year == 2025 else carryforward_from_2025
    other = carryforward_from_2025 if tax_year == 2025 else carryforward_from_2024
    if prior is None or other is not None:
        raise refuse('Form 8859', '1', "Form 8859 line 1 is the prior year's line 4: give only that year's carryforward.", "Form 8859 line 1 is the prior year's line 4: give only that year's carryforward.")
    if not reviewed:
        raise refuse('Form 8859', 'n/a', "Form 8859 input must be reviewed.", "Form 8859 input must be reviewed.")
    l1 = _a("line 1", prior)
    w1 = _a("worksheet line 1", tax_before_credits)
    w2 = _a("worksheet line 2", other_credits_total)
    l2 = max(ZERO, w1 - w2)
    l3 = min(l1, l2)
    return {"line1": l1, "line2": l2, "line3": l3, "schedule3_line6h": l3, "line4": l1 - l3}
