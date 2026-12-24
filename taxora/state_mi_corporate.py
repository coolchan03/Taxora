"""Michigan 2025 corporate income tax from the statute. UNVERIFIED LAYOUT: Form 4891 could not be opened (michigan.gov answered 403).

Source, read 2026-12-23 at legislature.mi.gov (cited, not pinned): MCL 206.623 (6%; business loss deducted after apportionment, ten years),
206.661 and 206.663 (sales factor only), 206.685 (no return or tax when apportioned receipts are under $350,000 or the tax is $100 or less).
Reading: the $100 test uses the tax after credits. Without receipts entered the $350,000 test is applied to zero, so enter them.
Refused: unreviewed input, credits above the tax. Not built: the small business alternative credit (206.671, entered with other credits; its
  income limits are adjusted yearly and not posted in the statute), unitary groups, insurers and banks, the flow-through entity tax.
"""
from decimal import Decimal

from taxora._state_corporation_law import CAPTIONS, factor, finish, label, less_loss, start
from taxora._state_lines import ZERO, nonneg, whole
from taxora.release_scope import require_state_package

RATE, RECEIPTS_FLOOR, TAX_FLOOR = Decimal("0.06"), Decimal(350000), Decimal(100)
ENTRY_CAPTIONS = {**CAPTIONS, "apportioned_gross_receipts": "Gross receipts apportioned to Michigan", "loss_deduction": "Michigan business loss carried forward"}


def compute_mi_corporate(*, federal_taxable_income="0", additions=0, subtractions=0, sales_in_state=0, sales_everywhere=0, loss_deduction=0,
                         apportioned_gross_receipts=0, credits=0, payments=0, reviewed=False):
    require_state_package("MI")
    p = "Michigan corporate income tax"
    s = start(p, reviewed, federal_taxable_income, additions, subtractions)
    s["sales_factor"] = factor(p, sales_in_state, sales_everywhere)
    s["apportioned_income"] = whole(s["net_income"] * s["sales_factor"])
    less_loss(p, s, "taxable_income", s["apportioned_income"], loss_deduction)
    s["apportioned_gross_receipts"] = nonneg(p, "apportioned gross receipts", apportioned_gross_receipts)
    out = finish(p, s, whole(s["taxable_income"] * RATE), 0, credits, payments)
    out["return_required"] = "yes" if s["apportioned_gross_receipts"] >= RECEIPTS_FLOOR and out["tax_after_credits"] > TAX_FLOOR else "no"
    if out["return_required"] == "no":
        out["tax_after_credits"], out["amount_due"], out["overpayment"] = ZERO, ZERO, out["payments"]
    return {**out, "verification": label("Michigan", "Form 4891", "MCL 206.623, 206.661, 206.663, 206.685")}
