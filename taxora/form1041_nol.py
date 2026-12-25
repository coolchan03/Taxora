"""Form 172 Part I (2025) for estates and trusts: the current-year NOL before carryovers.

Sources (pinned, official IRS text in references/federal/irs/2025):
  f172--2025.pdf (Rev. 12-2024) Part I lines 1-24, "For individuals, estates, and trusts".
  i172--2025.pdf "Line 1" (estates and trusts combine taxable income, charitable deduction,
    income distribution deduction and exemption), "Line 3" (Schedule D (Form 1041) net
    long-term loss), "Lines 19-22" (capital loss limitation), "Line 17" (section 1202
    exclusion, positive), "Line 23" (NOL deduction from other years, positive).
  Line 24 combines lines 1, 9, 17 and 21 through 23: the items that are added back to taxable
  income before the NOL deduction. A result below zero is the NOL.

Form 172 Part II (2025) for estates and trusts: carryback/carryover columns (lines 1, 2-8, 9, 10)
and the 80% limitation for an NOL deduction in a year after 2020 (i172 "NOL deduction limitation";
f1041 line 15b). Not built here: farming and insurance carryback elections, the Form 1041 line 15b
wiring on page 1 is in taxora/form1041_return.py (q["form172"] computes line 15b with
nol_deduction_limit_80; a hand-entered line 15b is refused there). Exact Decimal money.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0")
CAPITAL_LOSS_LIMIT = Decimal("3000")  # Form 172 line 19 for estates and trusts (Form 1041 rule)


def _pos(label, value):
    """Optional nonnegative input; None means zero."""
    if value is None:
        return ZERO
    amount = money(str(value))
    if amount < 0:
        raise refuse('Form 1041', 'see message', f"Form 172 line {label} is entered as a positive number and can't be negative.", f"Form 172 line {label} is entered as a positive number and can't be negative.")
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


PRE_2018_80_PERCENT_RATE = Decimal("0.8")  # section 172(a)(2)(B)(ii)


def _signed(label, value):
    """Optional signed input (Part II lines 2 and 7 may be negative); None means zero."""
    return ZERO if value is None else money(str(value))


def form172_part2_estate_trust(*, nol, columns=()):
    """Return Form 172 Part II lines 1-10 for an estate or trust.

    nol is the NOL to carry into the first column (line 1 of the first column). columns is a
    sequence of up to two mappings in the order of the form: the second preceding tax year first,
    then the first preceding tax year. Each mapping has:
      taxable_income   line 2 (signed; Form 1041 taxable income before the carryback), no charitable
      charitable_deduction   added to line 2 for estates and trusts (positive)
      net_capital_loss   line 3 (positive)
      section_1202_exclusion   line 4 (positive)
      qbi_deduction    line 5 (positive)
      agi_adjustment   line 6 (positive)
      itemized_adjustment   line 7 (signed; refigured miscellaneous and casualty deductions)
      exemption        line 8 (positive)
    Line 1 of each later column is line 10 of the column before it. Line 9 is the sum of lines 2-8
    floored at zero; line 10 is line 1 less line 9, floored at zero. The carryover to the subsequent
    year is line 10 of the last column given (the first preceding year), or nol when no column is
    given. Returns {"columns": [...], "carryover": Decimal}.
    """
    carried = money(str(nol))
    if carried < 0:
        raise refuse('Form 1041', '1', "Form 172 Part II line 1 is entered as a positive number and can't be negative.", "Form 172 Part II line 1 is entered as a positive number and can't be negative.")
    if len(columns) > 2:
        raise refuse('Form 1041', 'n/a', "Form 172 Part II has two carryback columns (second and first preceding year).", "Form 172 Part II has two carryback columns (second and first preceding year).")
    out = []
    for col in columns:
        l2 = _signed("2 taxable income", col.get("taxable_income")) + _pos("2 charitable", col.get("charitable_deduction"))
        l3 = _pos("3", col.get("net_capital_loss"))
        l4 = _pos("4", col.get("section_1202_exclusion"))
        l5 = _pos("5", col.get("qbi_deduction"))
        l6 = _pos("6", col.get("agi_adjustment"))
        l7 = _signed("7", col.get("itemized_adjustment"))
        l8 = _pos("8", col.get("exemption"))
        l9 = _max0(l2 + l3 + l4 + l5 + l6 + l7 + l8)
        l10 = _max0(carried - l9)
        out.append({"1": carried, "2": l2, "3": l3, "4": l4, "5": l5, "6": l6, "7": l7,
                    "8": l8, "9": l9, "10": l10})
        carried = l10
    return {"columns": out, "carryover": carried}


def nol_deduction_limit_80(*, tax_year, taxable_income, pre_2018_nol=None, post_2017_nol=None):
    """Return the section 172(a)(2) limit and the NOL deduction for a year after 2020.

    taxable_income is taxable income computed without the NOL deduction, QBI or section 250
    deductions (for an estate or trust: page 1 line 17 before line 15b, less lines 18, 19 and 21;
    line 15a is other deductions and is not the base). pre_2018_nol and post_2017_nol
    are the NOLs carried to the year. For tax years beginning after 2020 the limit is the pre-2018
    NOLs plus the lesser of the post-2017 NOLs or 80% of taxable income over the pre-2018 NOLs
    (i172 "NOL deduction limitation"). For earlier tax years the 80% rule does not apply.
    The deduction is the limit, capped at positive taxable income; pre-2018 NOLs are absorbed first,
    since they are the earliest. Returns a dict with limit, deduction, and the carryovers of each
    class. Carryovers from the limit's unused amounts stay available for later years.
    """
    ti = money(str(taxable_income))
    pre = _pos("pre-2018 NOL", pre_2018_nol)
    post = _pos("post-2017 NOL", post_2017_nol)
    if int(tax_year) >= 2021:
        eighty = (_max0(ti - pre) * PRE_2018_80_PERCENT_RATE).quantize(Decimal("0.01"), ROUND_HALF_UP)
        post_allowed = min(post, eighty)
    else:
        post_allowed = post
    limit = pre + post_allowed
    deduction = min(limit, _max0(ti))
    pre_used = min(pre, deduction)
    post_used = deduction - pre_used
    return {
        "limit": limit,
        "deduction": deduction,
        "pre_2018_carryover": pre - pre_used,
        "post_2017_carryover": post - post_used,
    }
