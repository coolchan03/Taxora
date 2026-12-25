"""Form 709 gift tax on cumulative taxable gifts and unified credit (2025). Draft.

Sources (read-only, references/federal/irs/2025/i709--2025.pdf):
  - "Table for Computing Gift Tax" (Column A-D bands 0-1,000,000+; top rate 40%).
  - Basic exclusion amount 2025: $13,990,000; basic credit amount 2025: $5,541,800
    ("Table of Basic Exclusion and Credit Amounts").
Method: see gift_tax(); lines 1-19 follow the printed Part 2 Tax Computation.
Gift tax payable for prior periods (and any foreign gift tax credit, state, or GST tax) is an
explicit caller input; not inferred. Line numbers checked against f709--2025.pdf Tax Computation.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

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


def gift_tax(*, sched_a_line11_current_taxable, sched_b_line3_prior_taxable="0.00",
             line7_applicable_credit=None, line8_prior_credits="0.00", line10_specific_exemption="0.00",
             line13_foreign_credit="0.00", line16_gst_tax="0.00", line18_prepaid="0.00") -> dict:
    """Form 709 Part 2 Tax Computation lines 1-19 (f709--2025.pdf).

    Line 3 = line 1 + line 2; line 4 = tax(3); line 5 = tax(2); line 6 = 4 - 5.
    Line 7 applicable credit: default is the 2025 basic credit (5,541,800) per the instructions
    when no DSUE/restored exclusion is supplied; the caller may pass another amount.
    Line 9 = max(7 - 8, 0); line 11 = max(9 - 10, 0); line 12 = min(6, 11); line 14 = 12 + 13;
    line 15 = max(6 - 14, 0); line 17 = 15 + 16; line 19 = 17 - 18 (when positive).
    """
    l1 = money(str(sched_a_line11_current_taxable))
    l2 = money(str(sched_b_line3_prior_taxable))
    if l1 < ZERO or l2 < ZERO:
        raise refuse(FORM, 'n/a', "Taxable gift amounts must not be negative.", "Taxable gift amounts must not be negative.")
    l3 = l1 + l2
    l4 = tentative_tax(l3)
    l5 = tentative_tax(l2)
    l6 = max(l4 - l5, ZERO)
    l7 = BASIC_CREDIT_2025 if line7_applicable_credit is None else money(str(line7_applicable_credit))
    l8 = money(str(line8_prior_credits))
    l9 = max(l7 - l8, ZERO)
    l10 = money(str(line10_specific_exemption))
    l11 = max(l9 - l10, ZERO)
    l12 = min(l6, l11)
    l13 = money(str(line13_foreign_credit))
    l14 = l12 + l13
    l15 = max(l6 - l14, ZERO)
    l16 = money(str(line16_gst_tax))
    l17 = l15 + l16
    l18 = money(str(line18_prepaid))
    l19 = max(l17 - l18, ZERO)
    return {"3": l3, "4": l4, "5": l5, "6": l6, "7": l7, "9": l9, "11": l11, "12": l12,
            "14": l14, "15": l15, "17": l17, "19": l19}
