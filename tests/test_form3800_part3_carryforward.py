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

    def test_carryforward_roll_uses_oldest_credit_vintage_first(self):
        out = carryforward_roll([
            {"tax_year": 2025, "current": "1000", "limit": "600"},
            {"tax_year": 2026, "current": "200", "limit": "900"},
        ])
        self.assertEqual(out[0]["carryforward_out"], [{"origin_year": 2025, "amount": Decimal("400.00")}])
        self.assertEqual(out[1]["used_by_origin"], {2025: Decimal("400.00"), 2026: Decimal("200.00")})
        self.assertEqual(out[1]["carryforward_out"], [])

    def test_carryforward_vintage_expires_after_twenty_years(self):
        out = carryforward_roll([
            {"tax_year": 2046, "current": "0", "limit": "1000"},
        ], credit_type="general", opening_vintages=[{"origin_year": 2025, "amount": "900"}])
        self.assertEqual(out[0]["expired"], Decimal("900.00"))
        self.assertEqual(out[0]["allowed"], Decimal("0.00"))

    def test_twentieth_carryforward_year_remains_available(self):
        out = carryforward_roll([{"tax_year": 2045, "current": "0", "limit": "1000"}],
                                opening_vintages=[{"origin_year": 2025, "amount": "900"}])
        self.assertEqual(out[0]["expired"], Decimal("0.00"))
        self.assertEqual(out[0]["allowed"], Decimal("900.00"))

    def test_source_defined_carryback_windows_are_returned_for_supported_classes(self):
        expected = {"general": 1, "marginal_oil_gas": 5, "section_6417_b": 3}
        for credit_type, years in expected.items():
            out = carryforward_roll([{"tax_year": 2025, "current": "0", "limit": "0"}],
                                    credit_type=credit_type)
            self.assertEqual(out[0]["carryback_period_years"], years)

    def test_part_iv_column_i_reconciles_credit_carryforward(self):
        from taxora.form3800_part3_carryforward import part_iv_row
        row = part_iv_row(before_passive="1000", after_passive="800", nonpassive="200",
                          applied="500", recaptured="100")
        self.assertEqual(row["carryforward"], Decimal("400.00"))

    def test_part_iv_rejects_applied_and_recaptured_amounts_above_available(self):
        from taxora.form3800_part3_carryforward import part_iv_row
        with self.assertRaises(ValueError):
            part_iv_row(before_passive="100", after_passive="80", nonpassive="20",
                        applied="80", recaptured="30")

    def test_roll_requires_consecutive_years_and_rejects_unknown_credit_class(self):
        with self.assertRaises(ValueError):
            carryforward_roll([{"tax_year": 2025, "current": "0", "limit": "0"},
                               {"tax_year": 2027, "current": "0", "limit": "0"}])
        with self.assertRaises(ValueError):
            carryforward_roll([{"tax_year": 2025, "current": "0", "limit": "0"}], credit_type="unknown")

    def test_part_iii_column_g_refuses_transfer_exceeding_available_credit(self):
        with self.assertRaises(ValueError):
            column_g("10", "20", "-31")

    def test_negative_limit_refused(self):
        with self.assertRaises(ValueError):
            carryforward_roll([{"tax_year": 2025, "current": "1", "limit": "-1"}])

    def test_opening_vintages_must_have_unique_origin_years(self):
        with self.assertRaisesRegex(ValueError, "one balance per origin year"):
            carryforward_roll([{"tax_year": 2026, "current": "0", "limit": "0"}],
                opening_vintages=[{"origin_year": 2025, "amount": "1"},
                                  {"origin_year": 2025, "amount": "2"}])

    def test_credit_and_limit_inputs_must_be_cents_exact(self):
        for values, opening in (
            ([{"tax_year": 2025, "current": "1.001", "limit": "1"}], ()),
            ([{"tax_year": 2025, "current": "1", "limit": "1.001"}], ()),
            ([{"tax_year": 2026, "current": "0", "limit": "1"}],
             ({"origin_year": 2025, "amount": "1.001"},)),
        ):
            with self.subTest(values=values, opening=opening), self.assertRaises(ValueError):
                carryforward_roll(values, opening_vintages=opening)

    def test_opening_vintage_must_originate_before_roll_period(self):
        with self.assertRaisesRegex(ValueError, "originate before"):
            carryforward_roll([{"tax_year": 2025, "current": "0", "limit": "0"}],
                opening_vintages=[{"origin_year": 2025, "amount": "1"}])


if __name__ == "__main__":
    unittest.main()
