"""2025 Form 1120-S excess net passive income worksheet tests; synthetic dollars."""
import unittest
from decimal import Decimal

from taxora.form1120s_excess_net_passive import calculate


BASE = {
    "accumulated_e_and_p_at_year_end": True,
    "gross_receipts": "1000000.00",
    "passive_investment_income": "400000.00",
    "directly_connected_deductions": "40000.00",
    "taxable_income": "120000.00",
}


class ExcessNetPassiveTests(unittest.TestCase):
    def test_all_worksheet_lines_and_tax_with_hand_calculated_result(self):
        result = calculate(**BASE)
        self.assertEqual(result["3"], Decimal("250000.0000"))
        self.assertEqual(result["4"], Decimal("150000.0000"))
        self.assertEqual(result["6"], Decimal("360000.00"))
        self.assertEqual(result["7"], Decimal("0.375"))
        self.assertEqual(result["8"], Decimal("135000.000000"))
        self.assertEqual(result["10"], Decimal("120000.00"))
        self.assertEqual(result["11"], Decimal("25200.00"))
        self.assertEqual(result["line23a"], Decimal("25200.00"))
        self.assertTrue(result["triggered"])
        self.assertEqual(result["sources"]["instructions_sha256"],
                         "eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2")

    def test_no_accumulated_e_and_p_means_zero_tax(self):
        result = calculate(**{**BASE, "accumulated_e_and_p_at_year_end": False})
        self.assertEqual(result["line23a"], Decimal("0.00"))
        self.assertFalse(result["triggered"])

    def test_threshold_equal_to_25_percent_is_not_taxable(self):
        result = calculate(**{**BASE, "passive_investment_income": "250000.00"})
        self.assertEqual(result["4"], Decimal("0.00"))
        self.assertEqual(result["line23a"], Decimal("0.00"))

    def test_taxable_income_caps_excess_net_passive_income(self):
        result = calculate(**{**BASE, "taxable_income": "50000.00"})
        self.assertEqual(result["10"], Decimal("50000.00"))
        self.assertEqual(result["line23a"], Decimal("10500.00"))

    def test_nonpositive_taxable_income_cannot_create_negative_tax(self):
        result = calculate(**{**BASE, "taxable_income": "-100.00"})
        self.assertEqual(result["10"], Decimal("0.00"))
        self.assertEqual(result["line23a"], Decimal("0.00"))

    def test_missing_year_end_e_and_p_status_or_taxable_income_refused(self):
        bad = dict(BASE)
        del bad["accumulated_e_and_p_at_year_end"]
        with self.assertRaises(TypeError):
            calculate(**bad)
        bad = dict(BASE)
        del bad["taxable_income"]
        with self.assertRaises(TypeError):
            calculate(**bad)

    def test_negative_amount_refused(self):
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            calculate(**{**BASE, "directly_connected_deductions": "-1"})


if __name__ == "__main__":
    unittest.main()
