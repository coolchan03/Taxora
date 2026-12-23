"""Rhode Island 2025 business corporation tax from the statute. UNVERIFIED LAYOUT: Forms RI-1120C and RI-1120S could not be opened (403).

Source, read 2026-12-23 at webserver.rilegislature.gov (cited, not pinned): R.I. Gen. Laws 44-11-2 (7% of apportioned net income, $400 minimum,
S corporations pay the minimum), 44-11-14(b) (receipts factor only for C corporations), 44-11-11(b) (loss carried forward 20 years from 2025).
Reading: losses are deducted before apportionment, as part of net income.
Refused: unreviewed input, credits below the minimum. Not built: combined reports, regulated investment companies, S corporation federal tax
  items, partnerships and LLC charges, the loss carryforward schedule and the list of adjustments (entered as totals).
"""
from decimal import Decimal

from taxora._state_corporation_law import CAPTIONS, factor, finish, label, less_loss, start
from taxora._state_lines import whole
from taxora.release_scope import require_state_package

RATE, MINIMUM = Decimal("0.07"), 400
ENTRY_CAPTIONS = {**CAPTIONS, "s_corporation": "S corporation (minimum tax only)"}


def compute_ri_corporate(*, s_corporation=False, federal_taxable_income="0", additions=0, subtractions=0, loss_deduction=0, sales_in_state=0,
                         sales_everywhere=0, credits=0, payments=0, reviewed=False):
    require_state_package("RI")
    p = "Rhode Island business corporation tax"
    s = start(p, reviewed, federal_taxable_income, additions, subtractions)
    less_loss(p, s, "taxable_income", s["net_income"], loss_deduction)
    s["sales_factor"] = factor(p, sales_in_state, sales_everywhere)
    s["apportioned_income"] = whole(s["taxable_income"] * s["sales_factor"])
    tax = Decimal(0) if s_corporation else whole(s["apportioned_income"] * RATE)
    return {**finish(p, s, tax, MINIMUM, credits, payments),
            "verification": label("Rhode Island", "Form RI-1120C or RI-1120S", "R.I. Gen. Laws 44-11-2, 44-11-14")}
