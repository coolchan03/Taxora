"""Maine 2025 corporate income tax from the statute. UNVERIFIED LAYOUT: Form 1120ME could not be opened (maine.gov/revenue answered 403).

Source, read 2026-12-23 at legislature.maine.gov (cited, not pinned): 36 M.R.S. 5200(1-A) rates for tax years from 2018; 5200(3) the tax on all
net income is computed first and then apportioned; 5211(8) sales factor only; 5102(8) S corporations only on built-in gains and passive income.
Refused: unreviewed input, credits above the tax. Not built: unitary groups, the list of modifications in 5200-A (entered as totals).
"""
from taxora._state_corporation_law import CAPTIONS, brackets, factor, finish, label, less_loss, start
from taxora._state_lines import whole
from taxora.release_scope import require_state_package

RATES = ((0, 0, "0.035"), (350000, 12250, "0.0793"), (1050000, 67760, "0.0833"), (3500000, 271845, "0.0893"))
ENTRY_CAPTIONS = CAPTIONS


def compute_me_corporate(*, federal_taxable_income="0", additions=0, subtractions=0, loss_deduction=0, sales_in_state=0, sales_everywhere=0,
                         credits=0, payments=0, reviewed=False):
    require_state_package("ME")
    p = "Maine corporate income tax"
    s = start(p, reviewed, federal_taxable_income, additions, subtractions)
    less_loss(p, s, "taxable_income", s["net_income"], loss_deduction)
    s["tax_on_all_income"], s["sales_factor"] = brackets(RATES, s["taxable_income"]), factor(p, sales_in_state, sales_everywhere)
    return {**finish(p, s, whole(s["tax_on_all_income"] * s["sales_factor"]), 0, credits, payments),
            "verification": label("Maine", "Form 1120ME", "36 M.R.S. 5200, 5211")}
