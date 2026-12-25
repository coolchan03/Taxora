"""North Carolina 2025 Form D-400 Schedule A (NC itemized deductions), lines 1-10.

Sources (pinned in data/nc-2025-sources-sha256.json): d401i.pdf, "Instructions for Form D-400 Schedule A".
  Line 2 real estate tax is at most $10,000 ($5,000 married filing separately). Line 3 = 1 + 2; line 4 = $20,000 (shared by spouses; when the
  spouses together claim more, the separate filer's share is prorated by the amount each paid); line 5 = smaller of 3 and 4.
  Line 7c = 7.5% of D-400 line 6 (not below zero); 7d = 7a - 7c, not below zero. Line 8: repayment over $3,000 is the deduction; $3,000 or less
  is the repayment less 2% of line 6 (not below zero). Line 10 = 5 + 6 + 7d + 8. Amounts are whole dollars.
Readings: the $10,000 real estate limit is applied before line 3. A separate filer's proration is on each spouse's line 3 amount.
Refused (ValueError): unreviewed input, negative amounts, a spouse amount for a filer who is not married filing separately.
Entered, not computed: mortgage interest, real estate taxes, charitable contributions (IRC 170), medical expenses (IRC 213), repayment.
Not built: Schedules S, PN, AM and the joint-account proration by income.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal(0)


def _w(v):
    return v.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _a(label, v):
    m = _w(money(v))
    if m < 0:
        raise refuse('State NC D400 Schedule A', 'n/a', f"North Carolina D-400 Schedule A {label} cannot be negative.", f"North Carolina D-400 Schedule A {label} cannot be negative.")
    return m


def schedule_a(*, filing_status, federal_agi, mortgage_interest="0", real_estate_tax="0", charitable="0", medical="0",
               claim_of_right_repayment="0", spouse_interest_and_tax=None, reviewed=False):
    require_state_package("NC")
    if not reviewed:
        raise refuse('State NC D400 Schedule A', 'n/a', "North Carolina D-400 Schedule A input must be reviewed.", "North Carolina D-400 Schedule A input must be reviewed.")
    if filing_status not in ("single", "mfj", "mfs", "hoh", "qss"):
        raise refuse('State NC D400 Schedule A', 'n/a', "North Carolina D-400 filing status must be one of single, mfj, qss, hoh, mfs.", "North Carolina D-400 filing status must be one of single, mfj, qss, hoh, mfs.")
    if spouse_interest_and_tax is not None and filing_status != "mfs":
        raise refuse('State NC D400 Schedule A', '4', "North Carolina D-400 Schedule A line 4 spouse amount applies to married filing separately only.", "North Carolina D-400 Schedule A line 4 spouse amount applies to married filing separately only.")
    agi = _w(money(federal_agi))
    l1 = _a("line 1", mortgage_interest)
    l2 = min(_a("line 2", real_estate_tax), Decimal(5000 if filing_status == "mfs" else 10000))
    l3 = l1 + l2
    l4 = Decimal(20000)
    if spouse_interest_and_tax is not None:
        combined = l3 + _a("line 4 spouse amount", spouse_interest_and_tax)
        if combined > 20000:
            l4 = _w(Decimal(20000) * l3 / combined)
    l5 = min(l3, l4)
    l6 = _a("line 6", charitable)
    l7a = _a("line 7a", medical)
    l7c = max(ZERO, _w(agi * Decimal("0.075")))
    l7d = max(ZERO, l7a - l7c)
    repaid = _a("line 8", claim_of_right_repayment)
    l8 = repaid if repaid > 3000 else max(ZERO, repaid - max(ZERO, _w(agi * Decimal("0.02"))))
    return {"line1": l1, "line2": l2, "line3": l3, "line4": l4, "line5": l5, "line6": l6, "line7a": l7a, "line7b": agi,
            "line7c": l7c, "line7d": l7d, "line8": l8, "line10": l5 + l6 + l7d + l8}
