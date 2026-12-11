"""Form 3800 Part III columns (g) and (j) and a draft carryforward roll. Synthetic amounts only.

Sources: references/federal/irs/2025/f3800--2025.pdf Part III column definitions; Part IV lines 1-6.
"""
import unittest
from decimal import Decimal

from taxora.form3800_part3_carryforward import carryforward_roll, column_g, column_j


class Form3800Part3Tests(unittest.TestCase):
    def test_column_g_combines_d_e_f(self):
        self.assertEqual(column_g("100", "50", "-20"), Decimal("130.00"))

    def test_column_j_smaller_of_h_or_g_less_i(self):
        self.assertEqual(column_j("200", "130", "30"), Decimal("100.00"))
        self.assertEqual(column_j("50", "130", "0"), Decimal("50.00"))

    def test_column_j_not_negative(self):
        self.assertEqual(column_j("100", "10", "50"), Decimal("0.00"))

    def test_carryforward_roll_across_years(self):
        out = carryforward_roll([
            {"current": "1000", "limit": "600"},
            {"current": "200", "limit": "900"},
        ])
        self.assertEqual(out[0]["carry_out"], Decimal("400.00"))
        self.assertEqual(out[1]["carry_in"], Decimal("400.00"))
        self.assertEqual(out[1]["allowed"], Decimal("600.00"))
        self.assertEqual(out[1]["carry_out"], Decimal("0.00"))

    def test_negative_limit_refused(self):
        with self.assertRaises(ValueError):
            carryforward_roll([{"current": "1", "limit": "-1"}])

    def test_unknown_or_missing_roll_fields_refused(self):
        with self.assertRaisesRegex(ValueError, "exactly current credit"):
            carryforward_roll([{"current": "1", "limit": "1", "source_year": 2025}])
        with self.assertRaisesRegex(ValueError, "exactly current credit"):
            carryforward_roll([{"current": "1"}])


if __name__ == "__main__":
    unittest.main()
