"""Form 3800 Part III columns (g) and (j) and a draft carryforward roll. Synthetic amounts only.

Sources: references/federal/irs/2025/f3800--2025.pdf Part III column definitions; Part IV lines 1-6.
"""
import unittest
from decimal import Decimal

from taxora.form3800_part3_carryforward import (
    carryforward_roll, column_g, column_j, part_iii_detail, part_iv_detail,
)


class Form3800Part3Tests(unittest.TestCase):
    def test_part_iii_detail_sums_rows_by_credit_line_and_applies_epe_formula(self):
        result = part_iii_detail([
            {"line": "1c", "passive": "100", "passive_allowed": "100", "nonpassive": "200",
             "passive_transfer": "0", "nonpassive_transfer": "-20",
             "epe": "50", "applied": "100", "item_count": 1,
             "registration_number": "REG-A", "credit_entity_ein": "12-3456789"},
            {"line": "1c", "passive": "25", "passive_allowed": "25", "nonpassive": "0",
             "passive_transfer": "0", "nonpassive_transfer": "0",
             "epe": "25", "applied": "75", "item_count": 2,
             "registration_number": "REG-B", "credit_entity_ein": "98-7654321"},
            {"line": "4b", "passive": "0", "passive_allowed": "0", "nonpassive": "40",
             "passive_transfer": "0", "nonpassive_transfer": "10",
             "epe": "0", "applied": "30"},
        ])
        self.assertEqual(result["lines"]["1c"], {
            "d": Decimal("125.00"), "e": Decimal("200.00"), "f": Decimal("-20.00"),
            "g": Decimal("305.00"), "h": Decimal("75.00"), "i": Decimal("175.00"),
            "j": Decimal("75.00"), "a": 3, "b": ["REG-A", "REG-B"],
            "c": ["12-3456789", "98-7654321"],
        })
        self.assertEqual(result["lines"]["4b"]["g"], Decimal("50.00"))
        self.assertEqual(result["totals"]["2"], {"d": Decimal("125.00"), "e": Decimal("200.00"),
            "f": Decimal("-20.00"), "g": Decimal("305.00"), "h": Decimal("75.00"),
            "i": Decimal("175.00"), "j": Decimal("75.00")})
        self.assertEqual(result["part_i"]["line1_nonpassive"], Decimal("180.00"))
        self.assertEqual(result["part_i"]["line2_passive"], Decimal("125.00"))
        self.assertTrue(result["part_v_detail_required"])

    def test_part_iii_detail_rejects_reserved_codes_and_transfer_overdraw(self):
        base = {"line": "1c", "passive": "10", "passive_allowed": "10", "nonpassive": "0",
                "passive_transfer": "0", "nonpassive_transfer": "0", "epe": "0", "applied": "0"}
        with self.assertRaises(ValueError):
            part_iii_detail([dict(base, line="1r")])
        with self.assertRaises(ValueError):
            part_iii_detail([dict(base, nonpassive_transfer="-11")])

    def test_part_iv_detail_reconciles_carryover_vintages_by_credit_line(self):
        result = part_iv_detail([
            {"line": "1c", "origin_year": 2023, "passive_before": "100",
             "passive_after": "80", "nonpassive": "20", "applied": "50", "adjusted": "10"},
            {"line": "1c", "origin_year": 2024, "passive_before": "0",
             "passive_after": "0", "nonpassive": "40", "applied": "10", "adjusted": "0"},
        ], tax_year=2025)
        self.assertEqual(result["lines"]["1c"], {
            "a": None, "b": 2024, "c": [], "d": Decimal("100.00"), "e": Decimal("80.00"),
            "f": Decimal("60.00"), "g": Decimal("60.00"), "h": Decimal("10.00"),
            "i": Decimal("70.00"),
        })
        self.assertEqual(result["totals"]["6"]["i"], Decimal("70.00"))

    def test_part_i_line2_uses_passive_carryovers_allowed_after_limitation(self):
        # Hand case: $100 passive carryover, only $80 allowed after the
        # passive activity limitation. Part I line 2 must receive $80;
        # Part IV keeps $100 in column (d) and $80 in column (e).
        result = part_iv_detail([{
            "line": "1c", "origin_year": 2024, "passive_before": "100",
            "passive_after": "80", "nonpassive": "0", "applied": "0",
            "adjusted": "0",
        }], tax_year=2025)
        self.assertEqual(result["lines"]["1c"]["d"], Decimal("100.00"))
        self.assertEqual(result["lines"]["1c"]["e"], Decimal("80.00"))
        self.assertEqual(result["part_i"]["line2_passive_carryovers"], Decimal("80.00"))

    def test_part_i_lines4_and5_only_route_nonpassive_vintages(self):
        # Hand case: passive $100/$80 (before/after); nonpassive carryforward
        # $40 and 2026 carryback $75 route separately from passive totals.
        result = part_iv_detail([
            {"line": "1c", "origin_year": 2024, "passive_before": "100",
             "passive_after": "80", "nonpassive": "40", "applied": "0",
             "adjusted": "0"},
            {"line": "1c", "origin_year": 2026, "carryback": True,
             "passive_before": "0", "passive_after": "0", "nonpassive": "75",
             "applied": "0", "adjusted": "0"},
        ], tax_year=2025)
        self.assertEqual(result["part_i"], {
            "line2_passive_carryovers": Decimal("80.00"),
            "line4_carryforward_nonpassive": Decimal("40.00"),
            "line5_carryback_nonpassive": Decimal("75.00"),
        })

    def test_part_iv_2026_carryback_is_explicit_and_routes_to_part_i_line_5(self):
        row = {"line": "1c", "origin_year": 2026, "carryback": True,
               "passive_before": "0", "passive_after": "0", "nonpassive": "75",
               "applied": "25", "adjusted": "0"}
        result = part_iv_detail([row], tax_year=2025)
        self.assertEqual(result["lines"]["1c"]["b"], 2026)
        self.assertEqual(result["part_i"]["line5_carryback_nonpassive"], Decimal("75.00"))
        self.assertTrue(result["part_vi_item_detail_present"] is False)
        with self.assertRaises(ValueError):
            part_iv_detail([dict(row, carryback=False)], tax_year=2025)

    def test_part_iv_same_credit_line_keeps_carryforward_and_carryback_routing_separate(self):
        result = part_iv_detail([
            {"line": "1c", "origin_year": 2024, "passive_before": "0",
             "passive_after": "0", "nonpassive": "40", "applied": "0", "adjusted": "0"},
            {"line": "1c", "origin_year": 2026, "carryback": True,
             "passive_before": "0", "passive_after": "0", "nonpassive": "75",
             "applied": "0", "adjusted": "0"},
        ], tax_year=2025)
        self.assertEqual(result["part_i"]["line4_carryforward_nonpassive"], Decimal("40.00"))
        self.assertEqual(result["part_i"]["line5_carryback_nonpassive"], Decimal("75.00"))

    def test_part_iv_detail_rejects_future_and_inconsistent_vintage(self):
        row = {"line": "1c", "origin_year": 2025, "passive_before": "100",
               "passive_after": "80", "nonpassive": "20", "applied": "50", "adjusted": "10"}
        with self.assertRaises(ValueError):
            part_iv_detail([row], tax_year=2025)
        with self.assertRaises(ValueError):
            part_iv_detail([dict(row, origin_year=2024, applied="101")], tax_year=2025)
        with self.assertRaisesRegex(ValueError, "20-year"):
            part_iv_detail([dict(row, origin_year=2004)], tax_year=2025)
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

    def test_unknown_or_missing_roll_fields_refused(self):
        with self.assertRaisesRegex(ValueError, "requires tax_year, current and limit"):
            carryforward_roll([{"tax_year": 2025, "current": "1", "limit": "1", "source_year": 2025}])
        with self.assertRaisesRegex(ValueError, "requires tax_year, current and limit"):
            carryforward_roll([{"tax_year": 2025, "current": "1"}])


if __name__ == "__main__":
    unittest.main()
