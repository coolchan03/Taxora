"""Texas franchise tax (report year 2025): revenue, no-tax-due check, EZ eligibility, status.

Pinned official figures (Texas Comptroller, https://comptroller.texas.gov/taxes/franchise/forms/2025-franchise.php,
read 2026-12-04):
  - No tax due threshold: $2.47 million (annualized total revenue <= threshold owes no tax).
  - EZ Computation eligibility: annualized total revenue of $20 million or less.

NOT pinned: the tax rates (0.75%, 0.375% retail/wholesale, 0.331% EZ). The Comptroller rates pages
tax-rates.php and rates.php returned HTTP 404, and the 2025 Information and Instructions PDF
(forms/05-914.pdf) was not text-readable. Rate computation is therefore refused until a readable,
pinned source is recorded here.
"""
from decimal import Decimal

from taxora.state_registry import jurisdiction_status

NO_TAX_DUE_THRESHOLD_2025 = Decimal("2470000")
EZ_REVENUE_LIMIT_2025 = Decimal("20000000")
REPORT_YEAR = 2025


class TxFranchiseError(ValueError):
    pass


def _money(value) -> Decimal:
    if not isinstance(value, Decimal):
        raise TxFranchiseError("Amounts must be Decimal; floats are refused.")
    if value < 0:
        raise TxFranchiseError("Negative revenue is refused.")
    return value


def total_revenue(lines) -> Decimal:
    total = Decimal("0")
    for line in lines:
        total += _money(line)
    return total


def no_tax_due_check(annualized_total_revenue: Decimal) -> bool:
    return _money(annualized_total_revenue) <= NO_TAX_DUE_THRESHOLD_2025


def tx_franchise_status(annualized_total_revenue: Decimal) -> dict:
    no_tax_due = no_tax_due_check(annualized_total_revenue)
    return {
        "jurisdiction": "TX",
        "report_year": REPORT_YEAR,
        "state_status": jurisdiction_status("TX")["status"],
        "no_tax_due": no_tax_due,
        "taxable_entity": not no_tax_due,
        "ez_eligible": annualized_total_revenue <= EZ_REVENUE_LIMIT_2025,
    }


def compute_tx_franchise_tax(annualized_total_revenue: Decimal) -> dict:
    if no_tax_due_check(annualized_total_revenue):
        return {"tax": Decimal("0"), "reason": "no_tax_due"}
    raise TxFranchiseError(
        "Texas franchise tax rate is unverified for report year 2025: the rate tables "
        "(tax-rates.php, rates.php) returned 404 and the 2025 instructions PDF (05-914.pdf) "
        "was not text-readable. Refusing to compute tax; the rate must be pinned from an "
        "official source first."
    )
