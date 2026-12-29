"""Maine 2025 Form 1120ME corporate income tax.

Official pinned sources (references/state-local/US-ME/2025/, SHA-256 in data/me-2025-sources-sha256.json; maine.gov/revenue):
  25_1120me_downloadable_fillable.pdf (lines 1-6), 25_1120me_all_instructions.pdf (line 5 rate schedule p. 4; Schedule A sales factor).
Rules read: line 4 adjusted federal taxable income = line 1 - line 2 + line 3; line 5 gross tax 3.5% to $350,000; $12,250 plus 7.93% over
  $350,000; $67,760 plus 8.33% over $1,050,000; $271,845 plus 8.93% over $3,500,000; Schedule A apportionment is the sales factor only
  (Maine sales over sales everywhere); the tax on all income is computed first and then apportioned.
Refused: unreviewed input, credits above the tax. Not built: unitary combined groups (Form CR), the Schedule 1A/1S modification lists,
  S corporation built-in gains and passive income.
"""
from taxora._state_corporation_law import CAPTIONS, brackets, factor, finish, less_loss, start
from taxora._state_lines import whole
from taxora.release_scope import require_state_package

RATES = ((0, 0, "0.035"), (350000, 12250, "0.0793"), (1050000, 67760, "0.0833"), (3500000, 271845, "0.0893"))
SOURCES = ("https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1120me_downloadable_fillable.pdf",
           "https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/25_1120me_all_instructions.pdf")
VERIFICATION = "Official pinned 2025 Maine Form 1120ME and instructions (maine.gov/revenue)."
ENTRY_CAPTIONS = CAPTIONS


def compute_me_corporate(*, federal_taxable_income="0", additions=0, subtractions=0, loss_deduction=0, sales_in_state=0, sales_everywhere=0,
                         credits=0, payments=0, reviewed=False):
    require_state_package("ME")
    p = "Maine corporate income tax"
    s = start(p, reviewed, federal_taxable_income, additions, subtractions)
    less_loss(p, s, "taxable_income", s["net_income"], loss_deduction)
    s["tax_on_all_income"], s["sales_factor"] = brackets(RATES, s["taxable_income"]), factor(p, sales_in_state, sales_everywhere)
    return {**finish(p, s, whole(s["tax_on_all_income"] * s["sales_factor"]), 0, credits, payments),
            "verification": VERIFICATION, "sources": SOURCES}
