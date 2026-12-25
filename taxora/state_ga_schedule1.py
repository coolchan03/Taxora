"""Georgia 2025 Form 500 Schedule 1, Adjustments to Income: lines 1-14, retirement exclusion (page 2) and military retirement exclusion (page 3).

Sources (pinned in data/ga-2025-sources-sha256.json): the 2025 IT-511 booklet, including the printed Schedule 1 (Rev. 07/09/25) pages 1-3 and its instructions.
  Line 6 = lines 1-5; line 13 = lines 7a-f + 8 + 9 + 10 + 11 + 12; line 14 = line 6 - line 13 (enter on Form 500 line 9, the sign matters).
  Retirement exclusion (page 2, per person): line 5 = lesser of earned income and $5,000 (zero if negative); line 14 = interest + dividends + alimony + capital gains +
  other income + IRA + pensions + rental/partnership income, not below zero; line 15 = 5 + 14; line 16 maximum = $35,000 (age 62-64, or under 62 and permanently disabled)
  or $65,000 (age 65 or older); line 17 = the lesser of 15 and 16 (7a/7d, or 7c/7f for disability).
  Military retirement exclusion (page 3, per person, under age 62): line 3 = lesser of taxable military retirement and $17,500; if retirement is above $17,500 and Georgia earned
  income is above $17,500, line 8 = lesser of line 1 and $35,000, else line 3.
Refused (ValueError): ages outside what the exclusion allows (under 62 and not disabled, with no military claim), military exclusion at 62 or older, negative amounts, part-year/nonresident
proration, an unreviewed input.
Entered, not computed: additions (lines 1-5), Social Security taxable portion (8), Path2College (9), US obligations interest (10), depreciation (3 and 11), other adjustments (12).
Not built: the part-year/nonresident prorated exclusion, the disallowed-state-tax formula for the donation credits, pass-through entity-tax adjustments.
"""
from decimal import Decimal

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")
EARNED_MAX = Decimal("5000")
MIL_BASE = Decimal("17500")
MIL_TOTAL = Decimal("35000")


def _a(label, v):
    m = money(v)
    if m < 0:
        raise refuse('State GA Schedule1', 'n/a', f"Georgia Schedule 1 {label} cannot be negative.", f"Georgia Schedule 1 {label} cannot be negative.")
    return m


def retirement_exclusion(*, age, permanently_disabled=False, earned_income="0", unearned_items=("0",)):
    """Schedule 1 page 2, one person: returns (line 15, line 16, line 17)."""
    require_state_package("GA")
    if isinstance(age, bool) or not isinstance(age, int) or age < 0:
        raise refuse('State GA Schedule1', 'n/a', "Georgia Schedule 1 age must be a non-negative whole number.", "Georgia Schedule 1 age must be a non-negative whole number.")
    if age >= 65:
        maximum = Decimal("65000")
    elif age >= 62 or permanently_disabled:
        maximum = Decimal("35000")
    else:
        raise refuse('State GA Schedule1', 'n/a', "Georgia Schedule 1 retirement exclusion requires age 62 or older, or permanent disability.", "Georgia Schedule 1 retirement exclusion requires age 62 or older, or permanent disability.")
    earned = money(earned_income)
    l5 = max(ZERO, min(earned, EARNED_MAX))
    l14 = max(ZERO, sum((money(x) for x in unearned_items), ZERO))
    l15 = l5 + l14
    return l15, maximum, min(l15, maximum)


def military_exclusion(*, age, taxable_military_retirement, georgia_earned_income="0"):
    """Schedule 1 page 3, one person: returns the amount for line 7b or 7e."""
    require_state_package("GA")
    if isinstance(age, bool) or not isinstance(age, int) or age < 0:
        raise refuse('State GA Schedule1', 'n/a', "Georgia Schedule 1 age must be a non-negative whole number.", "Georgia Schedule 1 age must be a non-negative whole number.")
    if age >= 62:
        raise refuse('State GA Schedule1', 'n/a', "Georgia Schedule 1 military retirement exclusion is for taxpayers under 62.", "Georgia Schedule 1 military retirement exclusion is for taxpayers under 62.")
    l1 = _a("taxable military retirement", taxable_military_retirement)
    l3 = min(l1, MIL_BASE)
    if l1 <= MIL_BASE:
        return l3
    if money(georgia_earned_income) <= MIL_BASE:
        return l3
    return min(l1, MIL_TOTAL)


def compute_schedule1(*, additions=("0", "0", "0", "0", "0"), retirement_taxpayer="0", military_taxpayer="0",
                      retirement_disability_taxpayer="0", retirement_spouse="0", military_spouse="0",
                      retirement_disability_spouse="0", social_security="0", path2college="0", us_obligations="0",
                      depreciation_subtraction="0", other_adjustments="0", part_year_or_nonresident=False, reviewed=False):
    require_state_package("GA")
    if not reviewed:
        raise refuse('State GA Schedule1', 'n/a', "Georgia Schedule 1 input must be reviewed.", "Georgia Schedule 1 input must be reviewed.")
    if part_year_or_nonresident:
        raise refuse('State GA Schedule1', 'n/a', "Georgia Schedule 1 part-year and nonresident prorated exclusions are not supported.", "Georgia Schedule 1 part-year and nonresident prorated exclusions are not supported.")
    if len(additions) != 5:
        raise refuse('State GA Schedule1', '1', "Georgia Schedule 1 additions must have exactly five entries (lines 1-5).", "Georgia Schedule 1 additions must have exactly five entries (lines 1-5).")
    adds = [_a(f"addition line {i + 1}", v) for i, v in enumerate(additions)]
    l6 = sum(adds, ZERO)
    s7 = [_a(n, v) for n, v in (("7a", retirement_taxpayer), ("7b", military_taxpayer), ("7c", retirement_disability_taxpayer),
                                ("7d", retirement_spouse), ("7e", military_spouse), ("7f", retirement_disability_spouse))]
    rest = [_a(n, v) for n, v in (("8", social_security), ("9", path2college), ("10", us_obligations),
                                  ("11", depreciation_subtraction), ("12", other_adjustments))]
    l13 = sum(s7, ZERO) + sum(rest, ZERO)
    l14 = l6 - l13
    return {"line6": l6, "line13": l13, "line14": l14}
