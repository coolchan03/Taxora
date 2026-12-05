import unittest
from decimal import Decimal

from taxora.state_tx_franchise import (
    TxFranchiseError,
    total_revenue,
    no_tax_due_check,
    tx_franchise_status,
    compute_tx_franchise_tax,
    NO_TAX_DUE_THRESHOLD_2025,
    EZ_REVENUE_LIMIT_2025,
)


class TxTotalRevenueTests(unittest.TestCase):
    def test_sums_revenue_lines(self):
        self.assertEqual(total_revenue([Decimal("100000"), Decimal("250000.50")]), Decimal("350000.50"))

    def test_empty_is_zero(self):
        self.assertEqual(total_revenue([]), Decimal("0"))

    def test_negative_line_refused(self):
        with self.assertRaises(TxFranchiseError):
            total_revenue([Decimal("100"), Decimal("-1")])


class TxNoTaxDueTests(unittest.TestCase):
    def test_threshold_pinned_to_official_2025_value(self):
        self.assertEqual(NO_TAX_DUE_THRESHOLD_2025, Decimal("2470000"))

    def test_at_threshold_is_no_tax_due(self):
        self.assertTrue(no_tax_due_check(Decimal("2470000")))

    def test_below_threshold_is_no_tax_due(self):
        self.assertTrue(no_tax_due_check(Decimal("100")))

    def test_above_threshold_is_taxable(self):
        self.assertFalse(no_tax_due_check(Decimal("2470000.01")))

    def test_negative_revenue_refused(self):
        with self.assertRaises(TxFranchiseError):
            no_tax_due_check(Decimal("-5"))


class TxStatusTests(unittest.TestCase):
    def test_below_threshold_status(self):
        s = tx_franchise_status(Decimal("1000000"))
        self.assertEqual(s["taxable_entity"], False)
        self.assertEqual(s["no_tax_due"], True)
        self.assertEqual(s["state_status"], "unsupported")
        self.assertEqual(s["jurisdiction"], "TX")

    def test_above_threshold_is_taxable_entity(self):
        s = tx_franchise_status(Decimal("3000000"))
        self.assertEqual(s["taxable_entity"], True)
        self.assertEqual(s["no_tax_due"], False)

    def test_ez_limit_pinned_to_official_2025_value(self):
        self.assertEqual(EZ_REVENUE_LIMIT_2025, Decimal("20000000"))
        self.assertTrue(tx_franchise_status(Decimal("3000000"))["ez_eligible"])
        self.assertFalse(tx_franchise_status(Decimal("20000001"))["ez_eligible"])


class TxRateRefusalTests(unittest.TestCase):
    def test_rate_computation_refused_with_diagnostic(self):
        with self.assertRaises(TxFranchiseError) as ctx:
            compute_tx_franchise_tax(Decimal("3000000"))
        msg = str(ctx.exception)
        self.assertIn("rate", msg.lower())
        self.assertIn("unverified", msg.lower())

    def test_no_tax_due_entity_still_returns_zero_without_rate(self):
        result = compute_tx_franchise_tax(Decimal("1000000"))
        self.assertEqual(result["tax"], Decimal("0"))
        self.assertEqual(result["reason"], "no_tax_due")


if __name__ == "__main__":
    unittest.main()
