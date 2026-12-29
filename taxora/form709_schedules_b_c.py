"""Form 709 (2024 and 2025) Schedule B (gifts from prior periods) totals and Schedule C (DSUE and
restored exclusion) lines 1-5, feeding Part II lines 2 and 7 (taxora/form709_tax.py gift_tax).

Sources (pinned): f709--2024.pdf / f709--2025.pdf Schedules B and C;
i709--2024.pdf page 1 and page 19 (basic exclusion amount $13,610,000 for 2024) and
i709--2025.pdf (basic exclusion amount $13,990,000 for 2025; Table for Computing Gift Tax).
  Schedule B: line 1 = column totals; 2 = total specific exemption (column d) over $30,000, if any;
    3 = column (e) total + line 2 -> Part II line 2. Per-period columns (c), (d) and (e), including the
    recalculation the instructions require, are caller inputs from the prior returns.
  Schedule C: 2 = total of column (e) (DSUE applied) for Parts 1 and 2; 4 = 1 + 2 + 3;
    5 = Table tentative tax on line 4 -> Part II line 7.
Refused (ValueError): a prior-period entry with a negative or missing column; DSUE applied (column e) above
DSUE received (column d), or DSUE received without a portability election; a basic exclusion amount (line
1) above that year's basic exclusion ($13,610,000 for 2024; $13,990,000 for 2025); a negative
restored exclusion; an unreviewed input set.
Not built: the prior-period recalculation itself, the restored exclusion amount computation (line 3 is
entered), and the DSUE application order (column (e) is entered).
"""
from decimal import ROUND_HALF_UP, Decimal

from taxora.form709_tax import tentative_tax
from taxora.money import CENT, money
from .diagnostics import refuse

ZERO = Decimal("0.00")
SPECIFIC_EXEMPTION_FLOOR = Decimal("30000.00")
BASIC_EXCLUSION_2024 = Decimal("13610000.00")
BASIC_EXCLUSION_2025 = Decimal("13990000.00")
BASIC_EXCLUSION = {2024: BASIC_EXCLUSION_2024, 2025: BASIC_EXCLUSION_2025}


def _amt(label, value):
    if value is None:
        raise refuse('Form 709', 'n/a', f"Missing Form 709 {label}; enter 0 if none.", f"Missing Form 709 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, str) else str(value))
    if amount < 0:
        raise refuse('Form 709', 'n/a', f"Form 709 {label} can't be negative.", f"Form 709 {label} can't be negative.")
    return amount


def schedule_b(*, periods, reviewed):
    """periods: list of {"credit": (c), "exemption": (d), "taxable": (e)}; an empty list means
    line 18a was answered No and no prior periods (all lines 0)."""
    if reviewed is not True:
        raise refuse('Form 709', 'n/a', "Form 709 Schedule B requires an explicitly reviewed input set.", "Form 709 Schedule B requires an explicitly reviewed input set.")
    c = sum((_amt("Schedule B column (c)", p.get("credit")) for p in periods), ZERO)
    d = sum((_amt("Schedule B column (d)", p.get("exemption")) for p in periods), ZERO)
    e = sum((_amt("Schedule B column (e)", p.get("taxable")) for p in periods), ZERO)
    l2 = max(d - SPECIFIC_EXEMPTION_FLOOR, ZERO)
    return {"1": {"c": c, "d": d, "e": e}, "2": l2, "3": e + l2, "part2_line_2": e + l2}


def schedule_c(*, line1, dsue_spouses, restored_exclusion, reviewed, tax_year=2025):
    """dsue_spouses: list of {"portability": bool, "received": (d), "applied": (e)}.
    ``tax_year`` is 2024 or 2025."""
    if type(tax_year) is not int or tax_year not in BASIC_EXCLUSION:
        raise refuse('Form 709', 'Tax year', f"Form 709 Schedule C is built for tax years 2024 and 2025, not {tax_year!r}.",
                     "Use tax year 2024 or 2025, whose official instructions are pinned.")
    limit = BASIC_EXCLUSION[tax_year]
    if reviewed is not True:
        raise refuse('Form 709', 'n/a', "Form 709 Schedule C requires an explicitly reviewed input set.", "Form 709 Schedule C requires an explicitly reviewed input set.")
    l1 = _amt("Schedule C line 1", line1)
    if l1 > limit:
        raise refuse('Form 709', '1', f"Form 709 Schedule C line 1 can't be more than the {tax_year} basic exclusion "
                         f"amount of ${limit:,.0f}.", f"Form 709 Schedule C line 1 can't be more than the {tax_year} basic exclusion "
                         f"amount of ${limit:,.0f}.")
    l2 = ZERO
    for s in dsue_spouses:
        received = _amt("Schedule C column (d)", s.get("received"))
        applied = _amt("Schedule C column (e)", s.get("applied"))
        if s.get("portability") is not True and received > 0:
            raise refuse('Form 709', 'n/a', "Form 709 Schedule C: DSUE can't be received without a portability "
                             "election.", "Form 709 Schedule C: DSUE can't be received without a portability "
                             "election.")
        if applied > received:
            raise refuse('Form 709', 'n/a', "Form 709 Schedule C column (e) can't be more than column (d).", "Form 709 Schedule C column (e) can't be more than column (d).")
        l2 += applied
    l3 = _amt("Schedule C line 3 (restored exclusion)", restored_exclusion)
    l4 = l1 + l2 + l3
    l5 = tentative_tax(l4, tax_year=tax_year).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"2": l2, "4": l4, "5": l5, "part2_line_7": l5}
