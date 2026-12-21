"""Arkansas 2025 Form AR1000F (full-year resident): lines 25-30 with the Regular Income Tax Table.

Sources (pinned in data/ar-2025-sources-sha256.json): the 2025 AR1000F/AR1000NR instructions and the 2025 Tax Tables (R 10/17/2025).
  Line 27 is the standard deduction (single, head of household, surviving spouse and married filing separately on different returns $2,470; married filing joint $4,940;
  the smaller of the standard deduction and line 25 when line 25 is less) or itemized deductions. Line 28 = line 25 - line 27. Line 29 is read from the table; line 30 = 29(A) + 29(B).
  Regular Income Tax Table: 950 printed rows in data/ar-2025-regular-tax-table.json, $100 wide, covering $0 to $100,001 (the first row is $0 up to $5,100 with zero tax). Above
  $100,001 the tax is $3,809 + 3.9% of the excess over $100,000 (printed note). The table is used as printed: it contains a benefit-recapture zone from about $94,600
  where the tax rises faster than the 3.9% marginal rate, so no flat formula reproduces it.
Refused (ValueError): the Low Income Tax Table, filing statuses 4 and 5 (separate-income proration of columns A and B), part-year/nonresident (AR1000NR), a dependent filer
(the $2,470 standard deduction does not apply to a dependent), negative net taxable income handled as zero tax, an unreviewed input.
Entered, not computed: line 25 adjusted gross income (after Arkansas additions and subtractions) and itemized deductions.
Not built: Schedules and AR-OI, credits, lines 31+, the Low Income table, MFS on the same return, AR1000NR, and the pass-through and corporate returns.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from taxora.money import money
from taxora.release_scope import require_state_package

_TABLE = Path(__file__).resolve().parent.parent / "data" / "ar-2025-regular-tax-table.json"
_ROWS = None
STANDARD = {1: Decimal("2470"), 2: Decimal("4940"), 3: Decimal("2470"), 6: Decimal("2470")}


def regular_table_tax(net_taxable_income):
    require_state_package("AR")
    global _ROWS
    x = Decimal(net_taxable_income)
    if x <= 0:
        return Decimal(0)
    if x >= 100001:
        return (Decimal(3809) + (x - 100000) * Decimal("0.039")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    if _ROWS is None:
        _ROWS = json.loads(_TABLE.read_text())
    for low, high, tax in _ROWS:
        if low <= x < high:
            return Decimal(tax)
    raise AssertionError("income not covered by the printed table")


def compute_ar1000f(*, filing_status, adjusted_gross_income, itemized_deductions=None, use_low_income_table=False,
                    dependent_filer=False, part_year_or_nonresident=False, reviewed=False):
    require_state_package("AR")
    if not reviewed:
        raise ValueError("Arkansas AR1000F input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("Arkansas AR1000F part-year and nonresident returns (AR1000NR) are not supported.")
    if use_low_income_table:
        raise ValueError("Arkansas AR1000F Low Income Tax Table is not supported.")
    if filing_status in (4, 5):
        raise ValueError("Arkansas AR1000F married filing separately (statuses 4 and 5) is not supported.")
    if filing_status not in STANDARD:
        raise ValueError("Arkansas AR1000F filing status must be 1, 2, 3 or 6.")
    if dependent_filer:
        raise ValueError("Arkansas AR1000F standard deduction does not apply to a dependent; not supported.")
    l25 = money(adjusted_gross_income)
    if itemized_deductions is None:
        l27 = min(STANDARD[filing_status], max(Decimal(0), l25))
    else:
        l27 = money(itemized_deductions)
        if l27 < 0:
            raise ValueError("Arkansas AR1000F itemized deductions cannot be negative.")
    l28 = max(Decimal(0), l25 - l27)
    l28w = l28.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    l29 = regular_table_tax(l28w)
    f = lambda d: Decimal(d).quantize(Decimal("0.00"))
    return {"line25": f(l25), "line27": f(l27), "line28": f(l28), "line29": f(l29), "line30": f(l29)}
