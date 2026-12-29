"""Vermont 2025 corporate income tax and business income tax from the official forms and instructions.

Official pinned sources (references/state-local/US-VT/2025/, SHA-256 in data/vt-2025-sources-sha256.json; tax.vermont.gov):
  CO-411-2025.pdf, CO-411-Instr-2025.pdf, BI-471-2025.pdf, BI-471-Instr-2025.pdf.
Rules read: 32 V.S.A. 5832 and the CO-411 tax computation schedule: 6% of the first $10,000; $600 plus 7% of the
excess over $10,000 up to $25,000; $1,650 plus 8.5% of the excess over $25,000. Minimum tax by Vermont gross
receipts: $100 up to $500,000; $500 to $1,000,000; $2,000 to $5,000,000; $6,000 to $300,000,000; $100,000 over
that. Small farm corporation $75 (solely owned by active participants, Vermont gross receipts under $100,000).
S corporations and partnerships or LLCs pay the $250 annual entity tax (BI-471; 32 V.S.A. 5915 and 5921).
Reading: a Vermont loss is deducted after apportionment.
Refused: unreviewed input, unknown entity, credits below the minimum. Not built: unitary groups, digital business
entities, the inactive out-of-state and 1120-H $0 exceptions, the partnership exemption for small investment holders,
payments for nonresident owners, the list of adjustments in 5811 (entered as totals), BI-471 Schedules BI-472/473/477.
"""
from decimal import Decimal

from taxora._state_corporation_law import CAPTIONS, brackets, factor, finish, less_loss, start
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
            "verification": ("Official pinned 2025 Vermont Forms CO-411 and BI-471 and their instructions "
                             "(tax.vermont.gov); 32 V.S.A. 5832, 5833, 5915, 5921.")}
