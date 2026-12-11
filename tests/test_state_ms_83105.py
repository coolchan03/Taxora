"""Mississippi Form 83-105 settlement (state item 2 draft). Source: 83105258.pdf line captions;
line 2 and 6 from state_ms_corporate (2025 83-100 rules). Hand traces in each test."""
import unittest
from taxora.state_ms_83105 import settle, MsSettlementError
from taxora.state_ms_corporate import franchise_tax_2025, corporate_income_tax_2025
from decimal import Decimal


def call_settle(**overrides):
    values = {
        "line3_credit": "0", "line5_taxable_income": "0", "line7_credit": "0",
        "line10_prior_overpayment": "0", "line11_estimates": "0", "line12_pte_credit": "0",
        "line15_interest": "0", "line16_late_interest": "0", "line17_late_penalty": "0",
        "line18_late_filing": "0", "line21_credited_next_year": "0",
    }
    values.update(overrides)
    return settle(**values)


class Ms83105(unittest.TestCase):
    def test_result_carries_the_hashed_2025_state_sources(self):
        result = call_settle(capital="0", assessed_property_value="0")
        evidence = result["source_evidence"]
        self.assertEqual(len(evidence["instructions"]["sha256"]), 64)
        self.assertEqual(set(evidence["forms"]), {"83-105", "83-110", "83-122", "83-125"})

    def test_balance_due(self):
        # capital 200,000 -> franchise (200,000 - 100,000) x 0.75/1,000 = 75.00 (per reviewed function).
        # income 50,000 -> income tax (reviewed bands) = corporate_income_tax_2025(50,000).
        cap = Decimal("200000"); ti = Decimal("50000")
        l2 = franchise_tax_2025(cap, Decimal("0")); l6 = corporate_income_tax_2025(ti)
        r = call_settle(capital="200000", assessed_property_value="0", line5_taxable_income="50000",
                        line11_estimates="10.00")
        self.assertEqual(r["line2"], f"{l2:.2f}")
        self.assertEqual(r["line6"], f"{l6:.2f}")
        self.assertEqual(r["line14"], f"{(l2 + l6 - Decimal('10')):.2f}")

    def test_overpayment_and_refund_line22(self):
        # Minimum franchise tax is $25; the $100 prior payment leaves $75 overpaid.
        # Line 21 credits $40 forward, leaving $35 to refund.
        r = call_settle(capital="0", assessed_property_value="0", line10_prior_overpayment="100",
                        line21_credited_next_year="40")
        self.assertEqual((r["line20"], r["line22"]), ("75.00", "35.00"))

    def test_credit_cannot_exceed_overpayment(self):
        with self.assertRaises(MsSettlementError):
            call_settle(capital="0", assessed_property_value="0", line10_prior_overpayment="10",
                        line21_credited_next_year="50")

    def test_negative_capital_refused(self):
        with self.assertRaises(MsSettlementError):
            call_settle(capital="-1", assessed_property_value="0")

    def test_missing_assessed_property_is_refused(self):
        with self.assertRaisesRegex(MsSettlementError, "83-110 line 14"):
            call_settle(capital="0")

    def test_settlement_returns_all_form_lines_and_computed_taxable_capital(self):
        result = call_settle(
            capital="200000", assessed_property_value="210000", months=6,
            capital_exemption="10000", line5_taxable_income="30000",
            line3_credit="0", line7_credit="0", line10_prior_overpayment="0",
            line11_estimates="0", line12_pte_credit="0", line15_interest="0",
            line16_late_interest="0", line17_late_penalty="0",
            line18_late_filing="0", line21_credited_next_year="0",
        )
        self.assertEqual(result["line1"], "95000.00")
        self.assertEqual(result["line2"], "25.00")
        self.assertEqual(result["line5"], "30000.00")
        self.assertEqual(result["line6"], "1200.00")
        self.assertEqual(result["line22"], "0.00")
        self.assertTrue(all(f"line{line}" in result for line in range(1, 23)))

    def test_negative_83_122_income_is_zeroed_for_form_83_105_line5(self):
        result = call_settle(capital="0", assessed_property_value="0", line5_taxable_income="-100")
        self.assertEqual(result["line5"], "0.00")
        self.assertEqual(result["line6"], "0.00")


if __name__ == "__main__":
    unittest.main()
