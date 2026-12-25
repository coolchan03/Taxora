"""Mississippi 2025 Form 84-161, Tax Credit for Income Tax Paid by Electing Pass-Through Entity: lines 1-6.

Source (pinned in data/ms-2025-sources-sha256.json): Form 84-161-25-8-1-000 and -2-000 (Rev. 10/25).
  Page 1 lists up to ten entities (name, FEIN, Mississippi taxable income, amount of tax paid); line 1C/1D totals them. Line 2C/2D totals the additional pages (page 2 lists more).
  Line 3C/3D = 1 + 2 (3D goes to Form 83-105 or 84-105 line 12). Line 4 is the net income tax due (Form 83-105 or 84-105 line 8). Line 5 = the lesser of 3D and 4;
  line 6 (excess credit) = 3D - 5.
Refused (ValueError): negative amounts, a row with no name or FEIN, more than ten entities on page 1 (extra entities go in `additional_entities`), an unreviewed input.
Not built: the Mississippi K-1 matching and the carryover treatment of the excess credit (line 6) on a later return.
"""
from decimal import Decimal

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")


def _entity(e):
    name, fein = str(e.get("name", "")).strip(), str(e.get("fein", "")).strip()
    if not name or not fein:
        raise refuse('State MS Pte Credit', 'n/a', "Mississippi 84-161 every entity needs a name and an FEIN.", "Mississippi 84-161 every entity needs a name and an FEIN.")
    income, tax = money(e.get("taxable_income", "0")), money(e.get("tax_paid", "0"))
    if income < 0 or tax < 0:
        raise refuse('State MS Pte Credit', 'n/a', "Mississippi 84-161 amounts cannot be negative.", "Mississippi 84-161 amounts cannot be negative.")
    return income, tax


def compute_84_161(entities, *, additional_entities=(), net_income_tax_due, reviewed=False):
    require_state_package("MS")
    if not reviewed:
        raise refuse('State MS Pte Credit', 'n/a', "Mississippi 84-161 input must be reviewed.", "Mississippi 84-161 input must be reviewed.")
    if len(entities) > 10:
        raise refuse('State MS Pte Credit', 'n/a', "Mississippi 84-161 page 1 holds ten entities; put the rest in additional_entities.", "Mississippi 84-161 page 1 holds ten entities; put the rest in additional_entities.")
    p1 = [_entity(e) for e in entities]
    p2 = [_entity(e) for e in additional_entities]
    l4 = money(net_income_tax_due)
    if l4 < 0:
        raise refuse('State MS Pte Credit', 'n/a', "Mississippi 84-161 net income tax due cannot be negative.", "Mississippi 84-161 net income tax due cannot be negative.")
    l1c, l1d = sum((x[0] for x in p1), ZERO), sum((x[1] for x in p1), ZERO)
    l2c, l2d = sum((x[0] for x in p2), ZERO), sum((x[1] for x in p2), ZERO)
    l3d = l1d + l2d
    l5 = min(l3d, l4)
    return {"line1C": l1c, "line1D": l1d, "line2C": l2c, "line2D": l2d, "line3C": l1c + l2c, "line3D": l3d,
            "line4": l4, "line5": l5, "line6": l3d - l5}
