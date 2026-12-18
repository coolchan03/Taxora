"""Form 2441 (2025), Child and Dependent Care Expenses: Part II credit (lines 2-11) and Part III dependent care benefits (lines 12-31).

Sources (pinned): f2441--2025 and i2441 (2025 pdfs), data/irs-v1b-sources-sha256.json.
  Part III: line 15 = 12 + 13 - 14; line 17 = smaller of 15 and 16; line 20 = smallest of 17, 18, 19 (not below zero);
  line 21 = $5,000 ($2,500 MFS) or the plan maximum if less; line 22 = benefits from a sole proprietorship or partnership;
  line 23 = 15 - 22; line 24 deductible = smallest of 20, 21, 22 (zero if line 22 is zero); line 25 excluded = smaller of 20 and 21 when line 22
  is zero, else (smaller of 20 and 21) - 24, not below zero; line 26 taxable = 23 - 25, not below zero (Form 1040 line 1e);
  line 27 = 3,000 (one qualifying person) or 6,000 (two or more); line 28 = 24 + 25; line 29 = 27 - 28 (zero or less: no credit);
  line 30 = column (d) total after removing benefits; line 31 = smaller of 29 and 30.
  Part II: line 3 = column (d) total capped at 3,000 / 6,000 (or line 31 when Part III is used); line 6 = smallest of 3, 4, 5 (not below zero);
  line 8 = the decimal for AGI on line 7 (.35 through $15,000, falling .01 for each $2,000 to .21 at $41,000-43,000, .20 above $43,000);
  line 9a = 6 x 8 (cent, half up); 9b = Worksheet A amount (2024 expenses paid in 2025, entered); 9c = 9a + 9b; line 11 = smaller of 9c and the
  entered tax liability limit (line 10, Credit Limit Worksheet).
Refused (ValueError): married filing separately on lines 19-21 (the instructions' rule isn't built); no qualifying person; negative amounts;
more than three persons; a column (d) amount from prepayment (flag); a missing line 10 limit; an unreviewed input.
Entered, not computed: earned income lines 4, 5, 18, 19 (including the student/disabled deemed income), line 10, line 9b.
Not built: Part I provider identification (name, EIN/SSN), the over-three persons statement, grace period and carryover details.
"""
from decimal import Decimal

from taxora.money import CENT, money

ZERO = Decimal("0.00")


def _a(label, v):
    m = money(v if isinstance(v, str) else str(v))
    if m < 0:
        raise ValueError(f"Form 2441 {label} cannot be negative.")
    return m


def _c(x):
    return x.quantize(CENT, rounding="ROUND_HALF_UP")


def decimal_for_agi(agi):
    a = _a("line 7", agi)
    if a <= 15000:
        return Decimal("0.35")
    if a > 43000:
        return Decimal("0.20")
    # 15,000-17,000 -> .34 ... 41,000-43,000 -> .21: one step per $2,000 above 15,000 (inclusive of the upper limit)
    steps = int((a - Decimal("15000.01")) // Decimal(2000)) + 1
    return Decimal("0.35") - Decimal("0.01") * steps


def benefits(*, received, carryover_used, forfeited_or_carried, qualified_expenses, earned_income, spouse_earned_income,
             plan_maximum, sole_prop_partnership_amount, qualifying_persons, married_filing_jointly, married_filing_separately=False,
             reviewed):
    if reviewed is not True:
        raise ValueError("Form 2441 requires an explicitly reviewed input set.")
    if married_filing_separately:
        raise ValueError("Form 2441 married filing separately rules for lines 19-21 are not built.")
    if qualifying_persons < 1:
        raise ValueError("Form 2441 needs at least one qualifying person.")
    l12, l13, l14 = _a("line 12", received), _a("line 13", carryover_used), _a("line 14", forfeited_or_carried)
    l15 = l12 + l13 - l14
    if l15 < 0:
        raise ValueError("Form 2441 line 15 can't be negative.")
    l16 = _a("line 16", qualified_expenses)
    l17 = min(l15, l16)
    l18 = _a("line 18", earned_income)
    l19 = _a("line 19", spouse_earned_income) if married_filing_jointly else l18
    l20 = max(ZERO, min(l17, l18, l19))
    l21 = min(Decimal("5000.00"), _a("plan maximum", plan_maximum))
    l22 = _a("line 22", sole_prop_partnership_amount)
    l23 = l15 - l22
    smaller = min(l20, l21)
    l24 = min(l20, l21, l22) if l22 > 0 else ZERO
    l25 = smaller if l22 == 0 else max(ZERO, smaller - l24)
    l26 = max(ZERO, l23 - l25)
    l27 = Decimal(6000) if qualifying_persons >= 2 else Decimal(3000)
    l28 = l24 + l25
    l29 = l27 - l28
    return {"line15": l15, "line17": l17, "line20": l20, "line21": l21, "line23": l23, "line24": l24, "line25": l25,
            "line26": l26, "line27": l27, "line28": l28, "line29": l29, "no_credit": l29 <= 0}


def credit(*, expenses_by_person, earned_income, spouse_earned_income, married_filing_jointly, agi, qualifying_persons,
           tax_liability_limit, worksheet_a_9b="0", line31=None, reviewed):
    if reviewed is not True:
        raise ValueError("Form 2441 requires an explicitly reviewed input set.")
    if not 1 <= qualifying_persons <= 3 or len(expenses_by_person) != qualifying_persons:
        raise ValueError("Form 2441 line 2 needs one to three qualifying persons with matching expense entries.")
    cap = Decimal(6000) if qualifying_persons >= 2 else Decimal(3000)
    l3 = _a("line 31", line31) if line31 is not None else min(sum((_a("column (d)", e) for e in expenses_by_person), ZERO), cap)
    l4 = _a("line 4", earned_income)
    l5 = _a("line 5", spouse_earned_income) if married_filing_jointly else l4
    l6 = max(ZERO, min(l3, l4, l5))
    l8 = decimal_for_agi(agi)
    l9a = _c(l6 * l8)
    l9c = l9a + _a("line 9b", worksheet_a_9b)
    if tax_liability_limit is None:
        raise ValueError("Form 2441 line 10 (Credit Limit Worksheet) is required.")
    l10 = _a("line 10", tax_liability_limit)
    return {"line3": l3, "line6": l6, "line8": l8, "line9a": l9a, "line9c": l9c, "line10": l10, "line11": min(l9c, l10)}
