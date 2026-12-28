"""Vermont 2025 corporate income tax and entity minimum tax from the statute. UNVERIFIED LAYOUT: Forms CO-411 and BI-471 could not be opened (403).

Source, read 2026-12-23 at legislature.vermont.gov, which calls its copy unofficial (cited, not pinned): 32 V.S.A. 5832 (rates, minimum tax by
Vermont gross receipts, in this form from 2023), 5833 (sales factor only), 5915 and 5921 ($250 for S corporations and partnerships).
Reading: a Vermont loss is deducted after apportionment.
Refused: unreviewed input, unknown entity, credits below the minimum. Not built: unitary groups, digital business entities, the partnership
  exemption for small investment holders, payments for nonresident owners, the list of adjustments in 5811 (entered as totals).
"""
from decimal import Decimal

from taxora._state_corporation_law import CAPTIONS, brackets, factor, finish, label, less_loss, start
from taxora._state_lines import nonneg, whole
from taxora.release_scope import require_state_package
from .diagnostics import refuse

RATES = ((0, 0, "0.06"), (10000, 600, "0.07"), (25000, 1650, "0.085"))
MINIMUMS = ((500000, 100), (1000000, 500), (5000000, 2000), (300000000, 6000))
ENTITIES = ("C corporation", "small farm corporation", "S corporation", "partnership or LLC")
ENTRY_CHOICES = {"entity": ENTITIES}
ENTRY_CAPTIONS = {**CAPTIONS, "vermont_gross_receipts": "Vermont gross receipts"}


def compute_vt_corporate(*, entity="C corporation", federal_taxable_income="0", additions=0, subtractions=0, sales_in_state=0, sales_everywhere=0,
                         loss_deduction=0, vermont_gross_receipts=0, credits=0, payments=0, reviewed=False):
    require_state_package("VT")
    p = "Vermont corporate income tax"
    s = start(p, reviewed, federal_taxable_income, additions, subtractions)
    if entity not in ENTITIES:
        raise refuse('State VT Corporate', 'n/a', f"{p}: the entity must be one of " + ", ".join(ENTITIES) + ".", f"{p}: the entity must be one of " + ", ".join(ENTITIES) + ".")
    receipts = s["vermont_gross_receipts"] = nonneg(p, "Vermont gross receipts", vermont_gross_receipts)
    s["sales_factor"] = factor(p, sales_in_state, sales_everywhere)
    s["apportioned_income"] = whole(s["net_income"] * s["sales_factor"])
    less_loss(p, s, "taxable_income", s["apportioned_income"], loss_deduction)
    tax = brackets(RATES, s["taxable_income"])
    if entity in ENTITIES[2:]:
        tax, minimum = Decimal(0), 250
    elif entity == "small farm corporation":
        if receipts >= 100000:
            raise refuse('State VT Corporate', 'n/a', f"{p}: a small farm corporation has less than $100,000 of Vermont gross receipts.", f"{p}: a small farm corporation has less than $100,000 of Vermont gross receipts.")
        minimum = 75
    else:
        minimum = next((m for top, m in MINIMUMS if receipts <= top), 100000)
    return {**finish(p, s, tax, minimum, credits, payments),
            "verification": label("Vermont", "Form CO-411 or BI-471", "32 V.S.A. 5832, 5833, 5915, 5921")}
