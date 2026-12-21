"""South Carolina 2025 SC1040 (full-year resident): lines 1-34.

Sources (pinned in data/sc-2025-sources-sha256.json): SC1040 instructions, SC1040TT tax tables (Revised 6/17/25) and the printed 2025 IIT packet.
  Line 3 = 1 + 2; line 5 = 3 - 4 (not below zero); line 6 from the SC1040TT; line 10 = lines 6 through 9; line 14 = lines 11 through 13;
  line 15 = line 10 - line 14, not below zero. Amounts are whole dollars.
  Tax (line 6): table rows are $50 wide below $7,000 and $100 wide from $7,000 to $99,900; the tax is the row's value. Every one of the 1,070 printed rows
  (stored in data/sc-2025-tax-table.json) matches: 0 up to the $3,560 point, then 3% of (band midpoint - 3,560) to 17,830, then 6% of the midpoint minus $642,
  rounded half up. Income of $100,000 or more uses the schedule: line 5 x 6% - $642.
  Line 11: 7% of the federal child and dependent care expense, at most $210 for one qualifying child or $420 for two or more; not allowed for married filing separately.
  Line 12: married filing jointly only; 0.007 x the lesser of $50,000 or the lower earner's SC qualified earned income, at most $350.
  Lines 16-34 (2025 IIT packet page 2): 23 = 16 + 17 + 18 + 19 + 20 + 21 + 22 (22 = 22a + 22b + 22c + 22d); 24 = 23 - 15 when positive;
  25 = 15 - 23 when positive; 29 = 26 use tax + 27 credit to 2026 + 28 contributions; 30 = 24 - 29 (refund); and 31 = 25 + (29 - 24 when positive), the tax due;
  32 = penalties + interest; 34 = 31 + 32 + 33 underpayment penalty. 33 has no arithmetic beyond the entered SC2210 amount.
Refused (ValueError): part-year/nonresident (Schedule NR), income that falls outside the table, negative inputs, filing statuses not allowed for a credit.
Entered, not computed: lines a-e additions, f-w subtractions (retirement, military, age 65, dependent exemption and the rest), lines 7-9 and 13 amounts.
Not built: Schedule NR, I-335 (3% business rate), SC1040TC credits, payments and refund lines 16-30, SC1040 pass-through and corporate returns.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from taxora.money import money
from taxora.release_scope import require_state_package

ZERO = Decimal("0.00")
BASE = Decimal("3560")
TOP_3 = Decimal("17830")
CONSTANT = Decimal("642")
_TABLE = Path(__file__).resolve().parent.parent / "data" / "sc-2025-tax-table.json"


def _w(v):
    return v.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def tax_from_midpoint(midpoint):
    require_state_package("SC")
    mid = Decimal(midpoint)
    if mid <= BASE:
        return Decimal(0)
    if mid <= TOP_3:
        return _w((mid - BASE) * Decimal("0.03"))
    return _w(mid * Decimal("0.06") - CONSTANT)


def tax_on_income(income):
    require_state_package("SC")
    income = money(str(income)) if not isinstance(income, Decimal) else income
    if income < 0:
        raise ValueError("South Carolina SC1040 income subject to tax cannot be negative.")
    income = _w(income)
    if income >= 100000:
        return _w(income * Decimal("0.06") - CONSTANT)
    width = 50 if income < 7000 else 100
    low = (income // width) * width
    return tax_from_midpoint(Decimal(low) + Decimal(width) / 2)


def _a(label, v):
    m = money(v)
    if m < 0:
        raise ValueError(f"South Carolina SC1040 {label} cannot be negative.")
    return m


def compute_sc1040(*, filing_status, federal_taxable_income, additions="0", subtractions="0", lump_sum_tax="0",
                   business_income_tax="0", catastrophe_tax="0", child_care_expense="0", qualifying_children=0,
                   lower_earner_qualified_income=None, other_nonrefundable_credits="0",
                   sc_withholding="0", estimated_payments="0", extension_payment="0", real_estate_withholding="0",
                   other_sc_withholding="0", tuition_credit="0", anhydrous_credit="0", milk_credit="0",
                   classroom_credit="0", parental_credit="0", use_tax="0", credit_to_next_year="0",
                   contributions="0", penalties="0", interest="0", underpayment_penalty="0",
                   part_year_or_nonresident=False, reviewed=False):
    require_state_package("SC")
    if not reviewed:
        raise ValueError("South Carolina SC1040 input must be reviewed.")
    if part_year_or_nonresident:
        raise ValueError("South Carolina SC1040 part-year and nonresident returns (Schedule NR) are not supported.")
    if filing_status not in ("single", "mfj", "mfs", "hoh", "qss"):
        raise ValueError("South Carolina SC1040 filing status must be one of single, mfj, mfs, hoh, qss.")
    fti = money(federal_taxable_income)
    if fti < 0:
        raise ValueError("South Carolina SC1040 line 1 is zero or less: enter zero and put the negative amount in subtraction line r.")
    adds, subs = _a("additions", additions), _a("subtractions", subtractions)
    l3 = fti + adds
    l5 = max(ZERO, l3 - subs)
    l6 = tax_on_income(l5)
    l7, l8, l9 = _a("line 7", lump_sum_tax), _a("line 8", business_income_tax), _a("line 9", catastrophe_tax)
    l10 = l6 + l7 + l8 + l9
    care = _a("child care expense", child_care_expense)
    if care and filing_status == "mfs":
        raise ValueError("South Carolina SC1040 child and dependent care credit is not allowed for married filing separately.")
    if isinstance(qualifying_children, bool) or not isinstance(qualifying_children, int) or qualifying_children < 0:
        raise ValueError("South Carolina SC1040 qualifying children must be a non-negative whole number.")
    cap11 = Decimal("210") if qualifying_children <= 1 else Decimal("420")
    l11 = min(cap11, _w(care * Decimal("0.07"))) if care else Decimal(0)
    if lower_earner_qualified_income is None:
        l12 = Decimal(0)
    else:
        if filing_status != "mfj":
            raise ValueError("South Carolina SC1040 two wage earner credit is for married filing jointly only.")
        le = _a("lower earner qualified earned income", lower_earner_qualified_income)
        l12 = min(Decimal("350"), _w(min(Decimal("50000"), le) * Decimal("0.007")))
    l13 = _a("line 13", other_nonrefundable_credits)
    l14 = l11 + l12 + l13
    l15 = max(Decimal(0), l10 - l14)
    # Payments and refundable credits, lines 16-22 (form page 2, 2025 IIT packet).
    l16 = _a("line 16", sc_withholding)
    l17 = _a("line 17", estimated_payments)
    l18 = _a("line 18", extension_payment)
    l19 = _a("line 19", real_estate_withholding)
    l20 = _a("line 20", other_sc_withholding)
    l21 = _a("line 21", tuition_credit)
    l22a = _a("line 22a", anhydrous_credit)
    l22b = _a("line 22b", milk_credit)
    l22c = _a("line 22c", classroom_credit)
    l22d = _a("line 22d", parental_credit)
    l22 = l22a + l22b + l22c + l22d
    l23 = l16 + l17 + l18 + l19 + l20 + l21 + l22
    l24 = max(ZERO, l23 - l15)                 # overpayment
    l25 = max(ZERO, l15 - l23)                 # amount due
    l26 = _a("line 26", use_tax)
    l27 = _a("line 27", credit_to_next_year)
    l28 = _a("line 28", contributions)
    l29 = l26 + l27 + l28
    l30 = max(ZERO, l24 - l29)                 # refund
    l31 = l25 + max(ZERO, l29 - l24)           # net tax due
    l32 = _a("line 32 penalties", penalties) + _a("line 32 interest", interest)
    l33 = _a("line 33", underpayment_penalty)
    l34 = l31 + l32 + l33
    f = lambda d: Decimal(d).quantize(Decimal("0.00"))
    return {"line3": f(l3), "line5": f(l5), "line6": f(l6), "line10": f(l10), "line11": f(l11), "line12": f(l12),
            "line14": f(l14), "line15": f(l15), "line16": f(l16), "line17": f(l17), "line18": f(l18),
            "line19": f(l19), "line20": f(l20), "line21": f(l21), "line22": f(l22), "line23": f(l23),
            "line24": f(l24), "line25": f(l25), "line26": f(l26), "line27": f(l27), "line28": f(l28),
            "line29": f(l29), "line30": f(l30), "line31": f(l31), "line32": f(l32), "line33": f(l33),
            "line34": f(l34)}
