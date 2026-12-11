"""Form 709 gift tax on cumulative taxable gifts and unified credit (2025). Draft.

Sources (read-only, references/federal/irs/2025/i709--2025.pdf):
  - "Table for Computing Gift Tax" (Column A-D bands 0-1,000,000+; top rate 40%).
  - Basic exclusion amount 2025: $13,990,000; basic credit amount 2025: $5,541,800
    ("Table of Basic Exclusion and Credit Amounts").
Method (draft): tentative tax = table tax on cumulative taxable gifts; unified credit against
gift tax = basic credit $5,541,800 less credit used in prior periods, limited to the tentative tax.
Gift tax payable for prior periods (and any foreign gift tax credit, state, or GST tax) is an
explicit caller input; not inferred. Form 709 line numbers are not verified in this pass.
"""
from decimal import Decimal

from taxora.money import money

FORM = "Form 709"
ZERO = Decimal("0.00")
BASIC_CREDIT_2025 = Decimal("5541800.00")
BASIC_EXCLUSION_2025 = Decimal("13990000.00")
# (over, not over, tax on amount over, rate on excess over)
GIFT_TAX_TABLE = (
    (Decimal("0"), Decimal("10000"), Decimal("0"), Decimal("0.18")),
    (Decimal("10000"), Decimal("20000"), Decimal("1800"), Decimal("0.20")),
    (Decimal("20000"), Decimal("40000"), Decimal("3800"), Decimal("0.22")),
    (Decimal("40000"), Decimal("60000"), Decimal("8200"), Decimal("0.24")),
    (Decimal("60000"), Decimal("80000"), Decimal("13000"), Decimal("0.26")),
    (Decimal("80000"), Decimal("100000"), Decimal("18200"), Decimal("0.28")),
    (Decimal("100000"), Decimal("150000"), Decimal("23800"), Decimal("0.30")),
    (Decimal("150000"), Decimal("250000"), Decimal("38800"), Decimal("0.32")),
    (Decimal("250000"), Decimal("500000"), Decimal("70800"), Decimal("0.34")),
    (Decimal("500000"), Decimal("750000"), Decimal("155800"), Decimal("0.37")),
    (Decimal("750000"), Decimal("1000000"), Decimal("248300"), Decimal("0.39")),
    (Decimal("1000000"), None, Decimal("345800"), Decimal("0.40")),
)


def tentative_tax(taxable_gifts) -> Decimal:
    amount = money(str(taxable_gifts))
    if amount <= ZERO:
        return ZERO
    for over, not_over, base, rate in GIFT_TAX_TABLE:
        if not_over is None or amount <= not_over:
            return base + rate * (amount - over)
    raise AssertionError("unreachable")


def gift_tax(*, cumulative_taxable_gifts, credit_used_prior_periods="0.00",
             gift_tax_paid_prior_periods="0.00") -> dict:
    """Return tentative tax, unified credit allowed, and net gift tax for the period."""
    taxable = money(str(cumulative_taxable_gifts))
    used = money(str(credit_used_prior_periods))
    if taxable < ZERO:
        raise ValueError("Cumulative taxable gifts must not be negative.")
    if used < ZERO or used > BASIC_CREDIT_2025:
        raise ValueError("Credit used in prior periods must be between 0 and the 2025 basic credit.")
    tentative = tentative_tax(taxable)
    available = BASIC_CREDIT_2025 - used
    credit = min(available, tentative)
    net = tentative - credit - money(str(gift_tax_paid_prior_periods))
    return {"tentative_tax": tentative, "unified_credit": credit, "net_tax": max(net, ZERO)}
