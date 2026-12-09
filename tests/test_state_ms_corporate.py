import unittest
from decimal import Decimal
from taxora.diagnostics import DiagnosticError

from taxora.state_ms_corporate import (
    MSCorporateError,
    corporate_income_tax_2025,
    franchise_tax_2025,
    SOURCE_EVIDENCE,
)


class MSCorporateIncomeTaxTests(unittest.TestCase):
    # Form 83-100 2025 instructions: 0% first $5,000; 4% next $5,000; 5% over $10,000.
    def test_zero_at_or_below_5000(self):
        self.assertEqual(corporate_income_tax_2025(Decimal("5000")), Decimal("0.00"))

    def test_four_percent_band(self):
        self.assertEqual(corporate_income_tax_2025(Decimal("8000")), Decimal("120.00"))  # 3,000 x 4%

    def test_top_of_four_percent_band(self):
        self.assertEqual(corporate_income_tax_2025(Decimal("10000")), Decimal("200.00"))  # 5,000 x 4%

    def test_five_percent_above_10000(self):
        self.assertEqual(corporate_income_tax_2025(Decimal("30000")), Decimal("1200.00"))  # 200 + 20,000 x 5%

    def test_negative_income_refused(self):
        with self.assertRaises(MSCorporateError) as ctx:
            corporate_income_tax_2025(Decimal("-1"))
        self.assertIsInstance(ctx.exception, DiagnosticError)
        self.assertEqual(ctx.exception.diagnostic.form, "Mississippi Form 83-105")
        self.assertEqual(ctx.exception.diagnostic.line, "83-105 taxable income")
        self.assertTrue(ctx.exception.diagnostic.fix)

    def test_float_refused(self):
        with self.assertRaises(MSCorporateError):
            corporate_income_tax_2025(30000.0)


class MSCorporateFranchiseTaxTests(unittest.TestCase):
    # $0.75 per $1,000 (or fractional part) of capital in excess of $100,000 for tax year 2025.
    def test_minimum_tax_applies_at_or_below_100000_capital(self):
        self.assertEqual(franchise_tax_2025(Decimal("0")), Decimal("25.00"))
        self.assertEqual(franchise_tax_2025(Decimal("100000")), Decimal("25.00"))

    def test_2025_corporate_rules_are_hash_pinned(self):
        self.assertEqual(len(SOURCE_EVIDENCE["sha256"]), 64)
        self.assertTrue(SOURCE_EVIDENCE["url"].startswith("https://www.dor.ms.gov/"))

    def test_fraction_of_thousand_rounds_up_and_minimum_applies(self):
        # excess 1 -> one fractional thousand -> 0.75, minimum $25
        self.assertEqual(franchise_tax_2025(Decimal("100001")), Decimal("25.00"))

    def test_rate_on_excess_capital(self):
        # excess 500,000 -> 500 thousands x 0.75 = 375.00
        self.assertEqual(franchise_tax_2025(Decimal("600000")), Decimal("375.00"))

    def test_fraction_thousand_counts_as_full(self):
        # excess 500,001 -> 501 thousands x 0.75 = 375.75
        self.assertEqual(franchise_tax_2025(Decimal("600001")), Decimal("375.75"))

    def test_negative_capital_refused(self):
        with self.assertRaises(MSCorporateError) as ctx:
            franchise_tax_2025(Decimal("-1"))
        self.assertEqual(ctx.exception.diagnostic.line, "83-105 capital")


if __name__ == "__main__":
    unittest.main()
