"""Schedule L end-of-year tie-out: total assets must equal total liabilities and equity.

Line numbers verified against the printed Form 1120 PDF (irs.gov/pub/irs-pdf/f1120.pdf,
text extracted locally with pdftotext): Schedule L line 15 = "Total assets" and line 28 =
"Total liabilities and shareholders' equity". Form 1120-S uses the same Schedule L layout.
"""
from taxora.balance_check import check_balance_sheet
from taxora.diagnostics import make

FORM = "Schedule L"
ASSETS_LINE = "15"
LIABILITIES_EQUITY_LINE = "28"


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
        "so that line 15 equals line 28.",
    )
    return False, [diag]
