"""Earned Income Credit (2025), Form 1040 line 27a, from the printed 2025 instructions
(i1040gi--2025.pdf): Step 1-2 eligibility checks, Worksheet A (no self-employment income),
Worksheet B (self-employed, Schedule C or SE income), and the EIC Table in taxora/eic_2025_table.py.

Printed rules used: investment income limit $11,950 (Step 2); age 25-64 when there is no
qualifying child (Step 1 requirement, supplied by the caller); Worksheet A Part 2 thresholds
$10,620 / $23,350 ($17,730 / $30,470 joint); Worksheet B Step 5 limits $19,104 / $50,434 /
$57,310 / $61,555 ($26,214 / $57,554 / $64,430 / $68,675 joint). Lookup: the band whose "at least"
amount is at or below the looked-up amount.

Refused, not computed: married filing separately and qualifying surviving spouse, foreign earned
income (Form 2555), nonresident aliens, Form 4797 filers, Schedule E, children without a valid SSN
as qualifying children (caller counts only children with valid SSNs), and the IRS-computed
figure. Review-only.
"""
from decimal import Decimal

from taxora.eic_2025_table import BANDS
from taxora.money import money

INVESTMENT_LIMIT = Decimal("11950")
MAX_BAND = 68650


class EicError(ValueError):
    pass


def table_credit(amount, status, children):
    """EIC Table lookup for a whole-dollar band; zero below the table or above its last band."""
    a = Decimal(amount)
    if a < 50:
        return Decimal("0")
    if a > MAX_BAND + 49:
        return Decimal("0")
    lo = int(a) // 50 * 50
    col = (0 if status in ("single", "hoh") else 4) + min(children, 3)
    return Decimal(BANDS[lo][col])


def _part2_threshold(status, children):
    joint = status == "mfj"
    if children == 0:
        return Decimal("17730" if joint else "10620")
    return Decimal("30470" if joint else "23350")


def _step5_threshold(status, children):
    joint = status == "mfj"
    table = {0: ("26214", "19104"), 1: ("57554", "50434"), 2: ("64430", "57310"), 3: ("68675", "61555")}
    return Decimal(table[min(children, 3)][0 if joint else 1])


def _amt(v, label):
    try:
        x = money(v)
    except (ValueError, TypeError) as exc:
        raise EicError(f"EIC {label}: {exc}") from None
    return x


def credit(*, status, children, agi, wages, investment_income="0", age_25_to_64=None,
           se_line3="0", se_other="0", se_line13="0", sch_c_line31="0", statutory="0"):
    """Return the EIC for Form 1040 line 27a as a cent string, with the worksheet used.

    status: "single", "hoh" or "mfj". children: qualifying children with valid SSNs (0-3+).
    agi: Form 1040 line 11a. wages: Step 5 wages (Worksheet A line 1 / Worksheet B line 4a).
    se_*, sch_c_line31, statutory: Worksheet B inputs (Schedule SE lines 3, 4b+5a, 13; Schedule C
    line 31; Schedule C statutory employee line 1). Worksheet B is used when any of these is nonzero.
    """
    if status not in ("single", "hoh", "mfj"):
        raise EicError("EIC is computed for single, head of household and married filing jointly only.")
    if type(children) is not int or children < 0:
        raise EicError("EIC qualifying children count must be a whole number, zero or more.")
    if children == 0 and age_25_to_64 is not True:
        return {"credit": "0.00", "worksheet": None, "reason": "no qualifying child and age 25-64 not confirmed"}
    inv = _amt(investment_income, "investment income")
    if inv > INVESTMENT_LIMIT:
        return {"credit": "0.00", "worksheet": None, "reason": "investment income over $11,950"}
    a = _amt(agi, "AGI")
    if a < 0:
        raise EicError("EIC AGI cannot be negative here; refused.")
    se_lines = [_amt(x, "self-employment input") for x in (se_line3, se_other, se_line13, sch_c_line31, statutory)]
    w = _amt(wages, "wages")
    if w < 0:
        raise EicError("EIC wages cannot be negative.")

    if not any(se_lines):
        # Worksheet A
        l1 = w
        l2 = table_credit(l1, status, children)
        if l2 == 0:
            return {"credit": "0.00", "worksheet": "A", "reason": "line 2 is zero"}
        l3 = a
        if l1 == l3 or l3 < _part2_threshold(status, children):
            l6 = l2
        else:
            l5 = table_credit(l3, status, children)
            l6 = min(l5, l2)
        return {"credit": format(l6.quantize(Decimal("0.01")), ".2f"), "worksheet": "A"}

    # Worksheet B
    se3, seo, se13, c31, stat = se_lines
    l1e = (se3 + seo) - se13
    l2c = c31
    l4b = l1e + l2c + stat + w
    if l4b <= 0:
        return {"credit": "0.00", "worksheet": "B", "reason": "total earned income is zero or less"}
    if l4b >= _step5_threshold(status, children):
        return {"credit": "0.00", "worksheet": "B", "reason": "total earned income at or over the Step 5 limit"}
    l7 = table_credit(l4b, status, children)
    if l7 == 0:
        return {"credit": "0.00", "worksheet": "B", "reason": "line 7 is zero"}
    if a == l4b or a < _part2_threshold(status, children):
        l11 = l7
    else:
        l10 = table_credit(a, status, children)
        l11 = min(l10, l7)
    return {"credit": format(l11.quantize(Decimal("0.01")), ".2f"), "worksheet": "B"}
