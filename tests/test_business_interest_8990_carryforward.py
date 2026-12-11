"""Form 8990 carryforward roll and Section III lines 23-25. Synthetic amounts only.

Sources: references/federal/irs/2025/f8990--2025.pdf Section I lines 1-5, Section III lines 23-25,
Section IV lines 30-31.
"""
import unittest
from decimal import Decimal

from taxora.business_interest_8990_carryforward import roll_years, section3_lines_23_25


class CarryforwardTests(unittest.TestCase):
    def test_lines_23_to_25(self):
        out = section3_lines_23_25("100", "25")
        self.assertEqual(out["25"], Decimal("125.00"))

    def test_disallowed_rolls_to_next_year_line2(self):
        years = [
            {"line1": "1000", "line3": "0", "line4": "0", "line30": "600"},
            {"line1": "500", "line3": "0", "line4": "0", "line30": "900"},
        ]
        out = roll_years(years)
        self.assertEqual(out[0]["line31"], Decimal("400.00"))
        self.assertEqual(out[1]["line2"], Decimal("400.00"))
        self.assertEqual(out[1]["line5"], Decimal("900.00"))
        self.assertEqual(out[1]["line31"], Decimal("0.00"))

    def test_prior_year_line2_is_included_in_next_year_line5(self):
        # 2025: 1,000 current expense, 600 allowed, 400 disallowed.
        # 2026: 500 current + 400 carryforward = 900; 750 allowed, 150 rolls.
        years = [
            {"line1": "1000", "line3": "0", "line4": "0", "line30": "600"},
            {"line1": "500", "line3": "0", "line4": "0", "line30": "750"},
            {"line1": "100", "line3": "0", "line4": "0", "line30": "200"},
        ]
        out = roll_years(years)
        self.assertEqual(out[1]["line2"], Decimal("400.00"))
        self.assertEqual(out[1]["line5"], Decimal("900.00"))
        self.assertEqual(out[1]["line31"], Decimal("150.00"))
        self.assertEqual(out[2]["line2"], Decimal("150.00"))
        self.assertEqual(out[2]["line5"], Decimal("250.00"))
        self.assertEqual(out[2]["line31"], Decimal("50.00"))

    def test_unknown_or_missing_year_fields_refused(self):
        with self.assertRaisesRegex(ValueError, "exactly lines 1, 3, 4 and 30"):
            roll_years([{"line1": "1", "line3": "0", "line4": "0", "line30": "0", "line5": "1"}])
        with self.assertRaisesRegex(ValueError, "exactly lines 1, 3, 4 and 30"):
            roll_years([{"line1": "1", "line3": "0", "line4": "0"}])

    def test_deduction_above_line5_refused(self):
        with self.assertRaises(ValueError):
            roll_years([{"line1": "100", "line3": "0", "line4": "0", "line30": "200"}])

    def test_negative_input_refused(self):
        with self.assertRaises(ValueError):
            section3_lines_23_25("-1", "0")
        with self.assertRaises(ValueError):
            roll_years([{"line1": "-1", "line3": "0", "line4": "0", "line30": "0"}])


if __name__ == "__main__":
    unittest.main()
