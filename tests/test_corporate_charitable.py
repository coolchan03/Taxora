"""Corporate charitable contribution limit, Form 1120 line 19 (10% limit, 5-year carryover)."""
import unittest
from decimal import Decimal
from taxora.corporate_charitable import charitable_limit, charitable_rollforward


class CharitableLimitTests(unittest.TestCase):
    def test_contributions_capped_at_ten_percent_of_base(self):
        # Base 100,000 (no NOL, no other deductions); 10% = 10,000; 15,000 contributed -> 5,000 carries out.
        r = charitable_limit(taxable_before_contributions="100000.00", nol_carryover="0.00",
                             contributions="15000.00", carryforward_in="0.00")
        self.assertEqual(r["deductible"], Decimal("10000.00"))
        self.assertEqual(r["carryforward_out"], Decimal("5000.00"))

    def test_carryforward_used_within_limit(self):
        # Available 2,000 + 3,000 = 5,000 <= 10,000 -> all deductible, nothing carries out.
        r = charitable_limit(taxable_before_contributions="100000.00", nol_carryover="0.00",
                             contributions="2000.00", carryforward_in="3000.00")
        self.assertEqual(r["deductible"], Decimal("5000.00"))
        self.assertEqual(r["carryforward_out"], Decimal("0.00"))

    def test_nol_carryover_reduces_base_before_ten_percent(self):
        # Base 100,000 - NOL 20,000 = 80,000; 10% = 8,000.
        r = charitable_limit(taxable_before_contributions="100000.00", nol_carryover="20000.00",
                             contributions="9000.00", carryforward_in="0.00")
        self.assertEqual(r["deductible"], Decimal("8000.00"))
        self.assertEqual(r["carryforward_out"], Decimal("1000.00"))

    def test_negative_base_gives_no_deduction(self):
        r = charitable_limit(taxable_before_contributions="-5000.00", nol_carryover="0.00",
                             contributions="100.00", carryforward_in="0.00")
        self.assertEqual(r["deductible"], Decimal("0.00"))
        self.assertEqual(r["carryforward_out"], Decimal("100.00"))

    def test_negative_contributions_refused(self):
        with self.assertRaises(ValueError):
            charitable_limit(taxable_before_contributions="100000.00", nol_carryover="0.00",
                             contributions="-1.00", carryforward_in="0.00")

    def test_negative_contributions_carries_line19_diagnostic(self):
        from taxora.diagnostics import DiagnosticError
        with self.assertRaises(DiagnosticError) as cm:
            charitable_limit(taxable_before_contributions="100000.00", nol_carryover="0.00",
                             contributions="-1.00", carryforward_in="0.00")
        self.assertEqual(cm.exception.diagnostic.form, "Form 1120")
        self.assertEqual(cm.exception.diagnostic.line, "19")
        self.assertTrue(cm.exception.diagnostic.fix)

    def test_multi_year_rollforward_carries_excess(self):
        result = charitable_rollforward([
            {"tax_year": 2025, "taxable_before_contributions": "100000.00",
             "nol_carryover": "0.00", "contributions": "15000.00"},
            {"tax_year": 2026, "taxable_before_contributions": "100000.00",
             "nol_carryover": "0.00", "contributions": "2000.00"},
        ])
        self.assertEqual(result["years"][0]["carryforward_in"], Decimal("0.00"))
        self.assertEqual(result["years"][0]["carryforward_out"], Decimal("5000.00"))
        self.assertEqual(result["years"][1]["carryforward_in"], Decimal("5000.00"))
        self.assertEqual(result["ending_carryforward"], Decimal("0.00"))

    def test_multi_year_rollforward_requires_consecutive_years(self):
        from taxora.diagnostics import DiagnosticError
        with self.assertRaises(DiagnosticError) as cm:
            charitable_rollforward([
                {"tax_year": 2025, "taxable_before_contributions": "0", "nol_carryover": "0", "contributions": "0"},
                {"tax_year": 2027, "taxable_before_contributions": "0", "nol_carryover": "0", "contributions": "0"},
            ])
        self.assertEqual(cm.exception.diagnostic.line, "19")


if __name__ == "__main__":
    unittest.main()
