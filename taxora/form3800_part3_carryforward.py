"""Form 3800 Part III column arithmetic and multi-year carryforward roll (2025). Draft.

Sources (read-only, references/federal/irs/2025/f3800--2025.pdf):
  - Part III column (g) = column (d) allowed after the passive activity limit + column (e) + column (f)
    (column (f) credit transfer election, negative when transferred out); column (j) net EPE amount =
    the smaller of column (h) or column (g) less column (i) (applied against tax in Part II), never below zero.
  - Part III line 2 = sum of lines 1a through 1zz (not split by credit code here).
  - Part IV carryforwards: line 3 = portion of line 2 allowed for 2025; line 4 = portion of Part IV line 6
    column (f) from carryforwards to 2025; line 6 = lines 1, 3, 4, and 5.
Carryforward roll (draft, simplified to one limit per year): credits available = current + carryforward in;
allowed = min(available, limit from Part II line 37/limit input); carryforward out = available - allowed.
Credit-specific carryforward periods and ordering are NOT built (not in the pinned text reviewed here).
Exact Decimal money; negative inputs refused except the column (f) transfer amounts.
"""
from decimal import Decimal

from taxora.money import money

FORM = "Form 3800"
ZERO = Decimal("0.00")


def column_g(d_allowed_after_passive, e_not_subject, f_transfer) -> Decimal:
    """Column (g) = (d) allowed after passive limit + (e) + (f)."""
    return money(str(d_allowed_after_passive)) + money(str(e_not_subject)) + money(str(f_transfer))


def column_j(h_epe, g, i_applied) -> Decimal:
    """Column (j) = smaller of (h) or (g) less (i), not below zero."""
    h = money(str(h_epe))
    gv = money(str(g))
    i = money(str(i_applied))
    if h < ZERO or i < ZERO:
        raise ValueError("EPE amounts cannot be negative.")
    return max(min(h, gv - i), ZERO)


def carryforward_roll(years) -> list:
    """Draft aggregate roll: current credit plus prior balance against an entered limit.

    Credit-specific form identity, source-year expiration, ordering, and the
    actual Part IV worksheets remain unmodeled. This utility is not sufficient
    to determine a tax-year filing amount.
    """
    if type(years) is not list or not years:
        raise ValueError("At least one year is required.")
    out = []
    carry = ZERO
    for y in years:
        if type(y) is not dict or set(y) != {"current", "limit"}:
            raise ValueError("Each draft year requires exactly current credit and reviewed limit.")
        current = money(str(y["current"]))
        limit = money(str(y["limit"]))
        if current < ZERO or limit < ZERO:
            raise ValueError("Current credit and limit cannot be negative.")
        available = carry + current
        allowed = min(available, limit)
        carry_out = available - allowed
        out.append({"carry_in": carry, "available": available, "allowed": allowed, "carry_out": carry_out})
        carry = carry_out
    return out
