"""Corporate NOL carryover roll-forward (Form 1120 line 29a, 80% limit; review-only)."""
import unittest
from decimal import Decimal
from taxora.corporate_nol_roll import roll_forward, roll_forward_years
from taxora.diagnostics import DiagnosticError


class NolRollTests(unittest.TestCase):
    def test_use_limited_to_80_percent_of_base(self):
        # Base 100,000; 80% = 80,000; prior 120,000 -> use 80,000, carry 40,000.
        r = roll_forward(prior_balance="120000.00", base="100000.00", generated="0.00")
        self.assertEqual(r["used"], Decimal("80000.00"))
        self.assertEqual(r["carryover_out"], Decimal("40000.00"))

    def test_use_limited_to_available_balance(self):
        r = roll_forward(prior_balance="5000.00", base="100000.00", generated="0.00")
        self.assertEqual(r["used"], Decimal("5000.00"))
        self.assertEqual(r["carryover_out"], Decimal("0.00"))

    def test_generated_loss_added_to_carryover(self):
        r = roll_forward(prior_balance="0.00", base="-30000.00", generated="30000.00")
        self.assertEqual(r["used"], Decimal("0.00"))
        self.assertEqual(r["carryover_out"], Decimal("30000.00"))

    def test_negative_base_uses_nothing(self):
        r = roll_forward(prior_balance="10000.00", base="-1.00", generated="0.00")
        self.assertEqual(r["used"], Decimal("0.00"))

    def test_negative_input_refused(self):
        with self.assertRaises(DiagnosticError) as cm:
            roll_forward(prior_balance="-1.00", base="100.00", generated="0.00")
        self.assertEqual(cm.exception.diagnostic.form, "Form 1120")
        self.assertEqual(cm.exception.diagnostic.line, "29a")

    def test_multi_year_roll_forward_preserves_each_year(self):
        result = roll_forward_years(
            prior_balance="120000.00",
            years=[
                {"tax_year": 2025, "base": "100000.00", "generated": "0.00"},
                {"tax_year": 2026, "base": "25000.00", "generated": "5000.00"},
            ],
        )
        self.assertEqual([row["used"] for row in result["years"]],
                         [Decimal("80000.00"), Decimal("20000.00")])
        self.assertEqual(result["years"][0]["carryover_out"], Decimal("40000.00"))
        self.assertEqual(result["carryover_out"], Decimal("25000.00"))

    def test_multi_year_requires_increasing_unique_years(self):
        with self.assertRaises(ValueError):
            roll_forward_years(prior_balance="1.00", years=[
                {"tax_year": 2026, "base": "1.00", "generated": "0.00"},
                {"tax_year": 2026, "base": "1.00", "generated": "0.00"},
            ])


if __name__ == "__main__":
    unittest.main()
