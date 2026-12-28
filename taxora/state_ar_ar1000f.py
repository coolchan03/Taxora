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
Lines 7A-7C and 33-51: `personal_tax_credits` ($29 per box or dependent; 65 Special when 65 or over without the line 18 exemption) and
  `settle_ar1000f` (lines 31, 32, 35, 36 entered).
Not built: Schedules and AR-OI, AR2441, AR1000TC, lines 52A-52B penalty, the Low Income table, MFS on the same return, AR1000NR, and the pass-through and corporate returns.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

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
        raise refuse('State AR Ar1000F', 'n/a', "Arkansas AR1000F input must be reviewed.", "Arkansas AR1000F input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State AR Ar1000F', 'n/a', "Arkansas AR1000F part-year and nonresident returns (AR1000NR) are not supported.", "Arkansas AR1000F part-year and nonresident returns (AR1000NR) are not supported.")
    if use_low_income_table:
        raise refuse('State AR Ar1000F', 'n/a', "Arkansas AR1000F Low Income Tax Table is not supported.", "Arkansas AR1000F Low Income Tax Table is not supported.")
    if filing_status in (4, 5):
        raise refuse('State AR Ar1000F', 'n/a', "Arkansas AR1000F married filing separately (statuses 4 and 5) is not supported.", "Arkansas AR1000F married filing separately (statuses 4 and 5) is not supported.")
    if filing_status not in STANDARD:
        raise refuse('State AR Ar1000F', 'n/a', "Arkansas AR1000F filing status must be 1, 2, 3 or 6.", "Arkansas AR1000F filing status must be 1, 2, 3 or 6.")
    if dependent_filer:
        raise refuse('State AR Ar1000F', 'n/a', "Arkansas AR1000F standard deduction does not apply to a dependent; not supported.", "Arkansas AR1000F standard deduction does not apply to a dependent; not supported.")
    l25 = money(adjusted_gross_income)
    if itemized_deductions is None:
        l27 = min(STANDARD[filing_status], max(Decimal(0), l25))
    else:
        l27 = money(itemized_deductions)
        if l27 < 0:
            raise refuse('State AR Ar1000F', 'n/a', "Arkansas AR1000F itemized deductions cannot be negative.", "Arkansas AR1000F itemized deductions cannot be negative.")
    l28 = max(Decimal(0), l25 - l27)
    l28w = l28.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    l29 = regular_table_tax(l28w)
    f = lambda d: Decimal(d).quantize(Decimal("0.00"))
    return {"line25": f(l25), "line27": f(l27), "line28": f(l28), "line29": f(l29), "line30": f(l29)}


CREDIT = Decimal(29)
_PERSON = ("age_65", "deaf", "blind", "claims_line18_retirement_exemption")


def personal_tax_credits(*, filing_status, dependents=0, taxpayer=None, spouse=None, reviewed=False):
    """Lines 7A-7C (to line 34). `taxpayer`/`spouse` are dicts with flags age_65, deaf, blind, claims_line18_retirement_exemption."""
    require_state_package("AR")
    if not reviewed:
        raise refuse('State AR Ar1000F', '7', "Arkansas AR1000F line 7 input must be reviewed.", "Arkansas AR1000F line 7 input must be reviewed.")
    if filing_status not in STANDARD:
        raise refuse('State AR Ar1000F', '7', "Arkansas AR1000F line 7 filing status must be 1, 2, 3 or 6.", "Arkansas AR1000F line 7 filing status must be 1, 2, 3 or 6.")
    if type(dependents) is not int or dependents < 0:
        raise refuse('State AR Ar1000F', '7B', "Arkansas AR1000F line 7B dependents must be a non-negative whole number.", "Arkansas AR1000F line 7B dependents must be a non-negative whole number.")
    if spouse is not None and filing_status != 2:
        raise refuse('State AR Ar1000F', '7A', "Arkansas AR1000F line 7A spouse credits are for filing status 2 only.", "Arkansas AR1000F line 7A spouse credits are for filing status 2 only.")
    people = [taxpayer or {}] + ([spouse or {}] if filing_status == 2 else [])
    boxes = 1 if filing_status in (3, 6) else 0
    for p in people:
        if set(p) - set(_PERSON) or any(type(v) is not bool for v in p.values()):
            raise refuse('State AR Ar1000F', '7A', "Arkansas AR1000F line 7A flags must be true or false: " + ", ".join(_PERSON) + ".", "Arkansas AR1000F line 7A flags must be true or false: " + ", ".join(_PERSON) + ".")
        boxes += 1 + p.get("age_65", False) + p.get("deaf", False) + p.get("blind", False)
        boxes += p.get("age_65", False) and not p.get("claims_line18_retirement_exemption", False)
    return {"line7a": CREDIT * boxes, "line7b": CREDIT * dependents, "line7c": CREDIT * (boxes + dependents)}


def settle_ar1000f(*, line30_tax, line34_personal_credits="0", line31_lump_sum_tax="0", line32_additional_tax="0",
                   line35_child_care="0", line36_tc_credits="0", line39a="0", line39b="0", line40="0", line41="0",
                   line42="0", line43_early_childhood="0", ar2441_allowed=None, line45="0", line48="0", line49="0",
                   amended=False, reviewed=False):
    """Lines 33-51 of a full-year resident return. Amounts round to whole dollars."""
    require_state_package("AR")
    if not reviewed:
        raise refuse('State AR Ar1000F', 'n/a', "Arkansas AR1000F settlement input must be reviewed.", "Arkansas AR1000F settlement input must be reviewed.")

    def a(label, v):
        m = money(v).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        if m < 0:
            raise refuse('State AR Ar1000F', 'n/a', f"Arkansas AR1000F {label} cannot be negative.", f"Arkansas AR1000F {label} cannot be negative.")
        return m

    l30, l31, l32 = a("line 30", line30_tax), a("line 31", line31_lump_sum_tax), a("line 32", line32_additional_tax)
    l33 = l30 + l31 + l32
    l34, l35, l36 = a("line 34", line34_personal_credits), a("line 35", line35_child_care), a("line 36", line36_tc_credits)
    l37 = l34 + l35 + l36
    l38 = max(Decimal(0), l33 - l37)
    pays = [a("line 39A", line39a), a("line 39B", line39b), a("line 40", line40), a("line 41", line41),
            a("line 42", line42), a("line 43", line43_early_childhood)]
    l45 = a("line 45", line45)
    if (pays[4] or l45) and not amended:
        raise refuse('State AR Ar1000F', '42', "Arkansas AR1000F lines 42 and 45 are for amended returns only.", "Arkansas AR1000F lines 42 and 45 are for amended returns only.")
    if pays[5]:
        if ar2441_allowed is None or l35 + pays[5] > a("Form AR2441 allowed amount", ar2441_allowed):
            raise refuse('State AR Ar1000F', '35', "Arkansas AR1000F lines 35 and 43 together cannot exceed the amount allowed on Form AR2441.", "Arkansas AR1000F lines 35 and 43 together cannot exceed the amount allowed on Form AR2441.")
    l44 = sum(pays, Decimal(0))
    l46 = l44 - l45
    l47 = max(Decimal(0), l46 - l38)
    l48, l49 = a("line 48", line48), a("line 49", line49)
    if l48 + l49 > l47:
        raise refuse('State AR Ar1000F', '48', "Arkansas AR1000F lines 48 and 49 cannot exceed the line 47 overpayment.", "Arkansas AR1000F lines 48 and 49 cannot exceed the line 47 overpayment.")
    return {"line33": l33, "line37": l37, "line38": l38, "line44": l44, "line46": l46, "line47": l47,
            "line48": l48, "line49": l49, "line50": l47 - l48 - l49, "line51": max(Decimal(0), l38 - l46)}
