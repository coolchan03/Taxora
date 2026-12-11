"""Mississippi Form 83-105 settlement (state item 2 draft). Source: 83105258.pdf line captions;
line 2 and 6 from state_ms_corporate (2025 83-100 rules). Hand traces in each test."""
import unittest
from taxora.state_ms_83105 import settle, MsSettlementError
from taxora.state_ms_corporate import franchise_tax_2025, corporate_income_tax_2025
from decimal import Decimal


class Ms83105(unittest.TestCase):
    def test_balance_due(self):
        # capital 200,000 -> franchise (200,000 - 100,000) x 0.75/1,000 = 75.00 (per reviewed function).
        # income 50,000 -> income tax (reviewed bands) = corporate_income_tax_2025(50,000).
        cap = Decimal("200000"); ti = Decimal("50000")
        l2 = franchise_tax_2025(cap); l6 = corporate_income_tax_2025(ti)
        r = settle(capital="200000", line5_taxable_income="50000", line11_estimates="10.00")
        self.assertEqual(r["line2"], f"{l2:.2f}")
        self.assertEqual(r["line6"], f"{l6:.2f}")
        self.assertEqual(r["line14"], f"{(l2 + l6 - Decimal('10')):.2f}")

    def test_overpayment_and_refund_line22(self):
        # zero tax (capital 0, income 0): line 9 = 0; line 13 = 100 prior overpayment; line 20 = 100 - (0 + 0) = 100;
        # line 21 credited 40 -> line 22 refund 60.
        r = settle(capital="0", line5_taxable_income="0", line10_prior_overpayment="100", line21_credited_next_year="40")
        self.assertEqual((r["line20"], r["line22"]), ("100.00", "60.00"))

    def test_credit_cannot_exceed_overpayment(self):
        with self.assertRaises(MsSettlementError):
            settle(capital="0", line5_taxable_income="0", line10_prior_overpayment="10", line21_credited_next_year="50")

    def test_negative_capital_refused(self):
        with self.assertRaises(MsSettlementError):
            settle(capital="-1", line5_taxable_income="0")


if __name__ == "__main__":
    unittest.main()
