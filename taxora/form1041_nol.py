"""Form 172 Part I (2025) for estates and trusts: the current-year NOL before carryovers.

Sources (pinned, official IRS text in references/federal/irs/2025):
  f172--2025.pdf (Rev. 12-2024) Part I lines 1-24, "For individuals, estates, and trusts".
  i172--2025.pdf "Line 1" (estates and trusts combine taxable income, charitable deduction,
    income distribution deduction and exemption), "Line 3" (Schedule D (Form 1041) net
    long-term loss), "Lines 19-22" (capital loss limitation), "Line 17" (section 1202
    exclusion, positive), "Line 23" (NOL deduction from other years, positive).
  Line 24 combines lines 1, 9, 17 and 21 through 23: the items that are added back to taxable
  income before the NOL deduction. A result below zero is the NOL.

Not built here: Form 172 Part II (carryback and carryover columns), the 80% limitation on
carryovers from post-2017 years (it applies to the line 15b deduction, not to this NOL),
farming and insurance losses, and the Form 1041 line 15b deduction itself. Exact Decimal money.
"""
from __future__ import annotations

from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0")
CAPITAL_LOSS_LIMIT = Decimal("3000")  # Form 172 line 19 for estates and trusts (Form 1041 rule)


def _pos(label, value):
    """Optional nonnegative input; None means zero."""
    if value is None:
        return ZERO
    amount = money(str(value))
    if amount < 0:
        raise ValueError(f"Form 172 line {label} is entered as a positive number and can't be negative.")
    return amount


def _max0(v):
    return v if v > 0 else ZERO


def form172_part1_estate_trust(*, taxable_income, charitable_deduction=None,
                               income_distribution_deduction=None, exemption=None,
                               nonbusiness_capital_losses=None, nonbusiness_capital_gains=None,
                               nonbusiness_deductions=None, nonbusiness_income=None,
                               business_capital_losses=None, business_capital_gains=None,
                               schedule_d_net_loss=None, section_1202_exclusion=None,
                               nol_from_other_years=None):
    """Return Form 172 Part I lines 1-24 for an estate or trust.

    taxable_income is Form 1041 line 22 (signed). The other amounts are positive numbers as on
    the form: Form 1041 line 13 charitable deduction, line 18 income distribution deduction and
    line 21 exemption; Form 172 lines 2, 3, 6, 7, 11, 12 and 17; schedule_d_net_loss is the
    Form 1041 Schedule D net short-term and long-term loss (a positive loss, zero if a gain);
    nol_from_other_years is line 23.
    """
    line1 = (money(str(taxable_income))
             + _pos("1 charitable deduction", charitable_deduction)
             + _pos("1 income distribution deduction", income_distribution_deduction)
             + _pos("1 exemption", exemption))
    l2 = _pos("2", nonbusiness_capital_losses)
    l3 = _pos("3", nonbusiness_capital_gains)
    l4 = _max0(l2 - l3)                       # line 4
    l5 = _max0(l3 - l2)                       # line 5
    l6 = _pos("6", nonbusiness_deductions)
    l7 = _pos("7", nonbusiness_income)
    l8 = l5 + l7                              # line 8
    l9 = _max0(l6 - l8)                       # line 9
    l10 = min(_max0(l8 - l6), l5)             # line 10 (no more than line 5)
    l11 = _pos("11", business_capital_losses)
    l12 = _pos("12", business_capital_gains)
    l13 = l10 + l12                           # line 13
    l14 = _max0(l11 - l13)                    # line 14
    l15 = l4 + l14                            # line 15
    l16 = _pos("16", schedule_d_net_loss)
    l17 = _pos("17", section_1202_exclusion)
    l18 = _max0(l16 - l17)                    # line 18
    l19 = min(l16, CAPITAL_LOSS_LIMIT)        # line 19 (zero when line 16 is zero)
    l20 = _max0(l18 - l19)                    # line 20
    l21 = _max0(l19 - l18)                    # line 21
    l22 = _max0(l15 - l20)                    # line 22
    l23 = _pos("23", nol_from_other_years)
    line24 = line1 + l9 + l17 + l21 + l22 + l23
    return {
        "1": line1, "4": l4, "5": l5, "8": l8, "9": l9, "10": l10, "13": l13, "14": l14,
        "15": l15, "18": l18, "19": l19, "20": l20, "21": l21, "22": l22,
        "23": l23, "24": line24,
        "nol": -line24 if line24 < 0 else ZERO,
    }
