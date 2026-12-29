"""Rhode Island 2025 business corporation tax (Forms RI-1120C, RI-1120S and RI-1065).

Official pinned sources (references/state-local/US-RI/2025/, SHA-256 in data/ri-2025-sources-sha256.json; tax.ri.gov):
  2025 RI-1120C_w.pdf, 2025 RI-1120S_w.pdf, 2025 1120C Instructions with Credit Worksheets.pdf,
  2025 RI-1120S Instructions.pdf, 2025 Business Corp General Instructions.pdf.
Rules read: R.I. Gen. Laws 44-11-2 (7% of apportioned net income, $400 minimum; S corporations pay the $400 minimum), receipts factor only
  for C corporations (RI-1120C Schedule A line 5, Schedule A lines 4-8), loss carried forward 20 years from 2025 (44-11-11(b)).
  Losses are deducted before apportionment, as part of net income.
Refused: unreviewed input, credits below the minimum. Not built: combined reports, regulated investment companies, S corporation federal tax
  items, partnerships and LLC charges, the loss carryforward schedule and the list of adjustments (entered as totals).
"""
from decimal import Decimal

from taxora._state_corporation_law import CAPTIONS, factor, finish, less_loss, start
from taxora._state_lines import whole
from taxora.release_scope import require_state_package

RATE, MINIMUM = Decimal("0.07"), 400
SOURCES = ("https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%20RI-1120C_w.pdf",
           "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%20RI-1120S_w.pdf",
           "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%201120C%20Instructions%20with%20Credit%20Worksheets.pdf",
           "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%20RI-1120S%20Instructions.pdf",
           "https://tax.ri.gov/sites/g/files/xkgbur541/files/2026-01/2025%20Business%20Corp%20General%20Instructions.pdf")
VERIFICATION = "Official pinned 2025 Rhode Island RI-1120C and RI-1120S forms and instructions (tax.ri.gov)."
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
            "verification": VERIFICATION, "sources": SOURCES}
