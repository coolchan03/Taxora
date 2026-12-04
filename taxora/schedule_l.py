"""Schedule L end-of-year tie-out: total assets must equal total liabilities and equity.

Line numbers used for the diagnostics:
  * Form 1120 / 1120-S Schedule L, line 14 = total assets (end of year column)
  * Form 1120 / 1120-S Schedule L, line 27 = total liabilities and stockholders' equity
These two line numbers are the ones to re-verify against the official form PDF before this
rule is marked DONE in COMPLETION_CHECKLIST.md (item 2.5 stays PARTIAL until then).
"""
from taxora.balance_check import check_balance_sheet
from taxora.diagnostics import make

FORM = "Schedule L"
ASSETS_LINE = "14"
LIABILITIES_EQUITY_LINE = "27"


def tie_out(assets: dict, liabilities: dict, equity: dict):
    """Return (balanced, list_of_diagnostics). Diagnostics name the line and the fix."""
    result = check_balance_sheet(assets, liabilities, equity)
    if result.balanced:
        return True, []
    diag = make(
        "blocker",
        FORM,
        f"{ASSETS_LINE} / {LIABILITIES_EQUITY_LINE}",
        f"Total assets {result.left_total} do not equal total liabilities and equity "
        f"{result.right_total}; difference {result.difference}.",
        "Correct the end-of-year balances in the accounts listed for the side with the difference "
        "so that line 14 equals line 27.",
    )
    return False, [diag]
