"""West Virginia 2025 Form IT-140 (full-year resident): lines 1-10.

Sources (pinned in data/wv-2025-sources-sha256.json): the 2025 Personal Income Tax booklet (IT-140 and instructions), the 2025 Tax Rate Schedules and the 2025 Tax Table.
  Line 4 = 1 + 2 - 3; line 6 = total exemptions x $2,000, or $500 when box (e) is zero; line 7 = line 4 - lines 5 and 6, not below zero;
  line 10 = line 8 - line 9 (credits cannot exceed line 8). Amounts are whole dollars.
  Line 8: filing status married filing separately always uses Rate Schedule II. Other statuses use the Tax Table below $100,000 and Rate Schedule I at $100,000 or more.
  Rate Schedule I: 2.22% under $10,000; $222.00 + 2.96% over $10,000 to $25,000; $666.00 + 3.33% over $25,000 to $40,000; $1,165.50 + 4.44% over $40,000 to $60,000;
  $2,053.50 + 4.82% over $60,000. Rate Schedule II is the same rates on half-size brackets (5,000 / 12,500 / 20,000 / 30,000; $111.00, $333, $582.75, $1,026.75).
  The Tax Table has 1,702 contiguous rows from $25 to $100,000 (data/wv-2025-tax-table.json); each row's tax equals Rate Schedule I at the row midpoint, rounded half up.
Refused (ValueError): part-year/nonresident (nonresident calculation schedule), taxable income from $1 to $24 (the table starts at $25), filing status outside 1-5,
negative inputs, credits above tax, an unreviewed input.
Entered, not computed: Schedule M additions (line 2) and subtractions (line 3), the low-income earned income exclusion (line 5), credits (Tax Credit Recap).
Not built: Schedule M, the exclusion worksheet, Schedule SCTC-A, credits, penalties (IT-210), use tax and lines 11-30.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from taxora.money import money

_TABLE = Path(__file__).resolve().parent.parent / "data" / "wv-2025-tax-table.json"
_ROWS = None


def _w(v):
    return v.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _bands(mfs):
    if mfs:
        return ((5000, Decimal("0"), None), (12500, Decimal("111.00"), 5000), (20000, Decimal("333"), 12500),
                (30000, Decimal("582.75"), 20000), (None, Decimal("1026.75"), 30000))
    return ((10000, Decimal("0"), None), (25000, Decimal("222.00"), 10000), (40000, Decimal("666.00"), 25000),
            (60000, Decimal("1165.50"), 40000), (None, Decimal("2053.50"), 60000))


RATES = (Decimal("0.0222"), Decimal("0.0296"), Decimal("0.0333"), Decimal("0.0444"), Decimal("0.0482"))


def rate_schedule_tax(taxable_income, mfs=False):
    x = Decimal(taxable_income)
    if x <= 0:
        return Decimal(0)
    for i, (upper, base, over) in enumerate(_bands(mfs)):
        if upper is None or x < upper:
            return _w(base + (x if over is None else x - over) * RATES[i])
    raise AssertionError("unreachable")


def tax_table_tax(taxable_income):
    global _ROWS
    x = Decimal(taxable_income)
    if x == 0:
        return Decimal(0)
    if _ROWS is None:
        _ROWS = json.loads(_TABLE.read_text())
    for low, high, tax in _ROWS:
        if low <= x < high:
            return Decimal(tax)
    raise ValueError("West Virginia IT-140 taxable income from $1 to $24 is not covered by the tax table.")


def _a(label, v):
    m = money(v)
    if m < 0:
        raise ValueError(f"West Virginia IT-140 {label} cannot be negative.")
    return m


def compute_it140(*, filing_status, federal_agi, additions="0", subtractions="0", low_income_exclusion="0",
                  total_exemptions=0, credits="0", part_year_or_nonresident=False, reviewed=False):
    if not reviewed:
        raise ValueError("West Virginia IT-140 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("West Virginia IT-140 part-year and nonresident returns are not supported.")
    if filing_status not in (1, 2, 3, 4, 5):
        raise ValueError("West Virginia IT-140 filing status must be 1 (single), 2 (head of household), 3 (joint), 4 (separate) or 5 (widow[er]).")
    if isinstance(total_exemptions, bool) or not isinstance(total_exemptions, int) or total_exemptions < 0:
        raise ValueError("West Virginia IT-140 total exemptions must be a non-negative whole number.")
    l1 = money(federal_agi)
    l2, l3, l5, cr = _a("line 2", additions), _a("line 3", subtractions), _a("line 5", low_income_exclusion), _a("credits", credits)
    l4 = l1 + l2 - l3
    l6 = Decimal(total_exemptions) * 2000 if total_exemptions else Decimal(500)
    l7 = max(Decimal(0), _w(l4 - l5 - l6))
    if filing_status == 4 or l7 >= 100000:
        l8 = rate_schedule_tax(l7, mfs=filing_status == 4)
    else:
        l8 = tax_table_tax(l7)
    if cr > l8:
        raise ValueError("West Virginia IT-140 credits (line 9) cannot exceed line 8.")
    f = lambda d: Decimal(d).quantize(Decimal("0.00"))
    return {"line4": f(l4), "line6": f(l6), "line7": f(l7), "line8": f(l8), "line9": f(cr), "line10": f(l8 - cr)}
