"""Form 709 gift tax computation. Synthetic amounts only.

Source: references/federal/irs/2025/i709--2025.pdf: Table for Computing Gift Tax; basic exclusion
$13,990,000 and basic credit $5,541,800 for 2025.
"""
import unittest
from decimal import Decimal

from taxora.form709_tax import gift_tax, tentative_tax


class GiftTaxTests(unittest.TestCase):
    def test_table_bands(self):
        self.assertEqual(tentative_tax(Decimal("10000")), Decimal("1800.00"))
        self.assertEqual(tentative_tax(Decimal("20000")), Decimal("3800.00"))
        self.assertEqual(tentative_tax(Decimal("1000000")), Decimal("345800.00"))
        self.assertEqual(tentative_tax(Decimal("1500000")), Decimal("345800") + Decimal("0.40") * Decimal("500000"))

    def test_zero_gifts_zero_tax(self):
        self.assertEqual(tentative_tax(Decimal("0")), Decimal("0.00"))

    def test_small_gifts_fully_sheltered_by_unified_credit(self):
        out = gift_tax(cumulative_taxable_gifts="5000000")
        self.assertEqual(out["unified_credit"], out["tentative_tax"])
        self.assertEqual(out["net_tax"], Decimal("0.00"))

    def test_credit_reduced_by_prior_use(self):
        out = gift_tax(cumulative_taxable_gifts="13000000", credit_used_prior_periods="1000000")
        self.assertEqual(out["unified_credit"], Decimal("5541800") - Decimal("1000000"))
        self.assertEqual(out["net_tax"], out["tentative_tax"] - out["unified_credit"])

    def test_prior_gift_tax_paid_reduces_net_tax_not_below_zero(self):
        out = gift_tax(cumulative_taxable_gifts="20000000", gift_tax_paid_prior_periods="10000000")
        self.assertEqual(out["net_tax"], Decimal("0.00"))

    def test_invalid_prior_credit_refused(self):
        with self.assertRaises(ValueError):
            gift_tax(cumulative_taxable_gifts="1", credit_used_prior_periods="9999999999")


if __name__ == "__main__":
    unittest.main()
