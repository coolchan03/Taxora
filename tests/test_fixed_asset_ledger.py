"""Fixed-asset ledger workpaper: 2025 MACRS, basis records and Form 4797 disposal routes."""
import unittest

from taxora.fixed_asset_ledger import build_ledger, calculate_asset


def asset(**changes):
    row = {
        "description": "Synthetic equipment",
        "placed_in_service": "2025-03-01",
        "cost": "10000.00",
        "business_use_percent": 100,
        "recovery_years": 5,
        "convention": "HY",
    }
    row.update(changes)
    return row


def truck(**changes):
    # Taxpayer's light-duty truck: 5-year property, half-year, placed in service February 2023.
    row = asset(description="Light-duty truck", placed_in_service="2023-02-15", prior_depreciation="5200.00",
                disposed="2025-05-15", proceeds="7000.00", recapture_section="1245", reviewed=True)
    row.update(changes)
    return row


DETAIL_1250 = {"straight_line": True, "residential_rental": False, "line_26a": "0",
               "applicable_percentage": "100", "line_26d": "0"}


class ActiveAsset(unittest.TestCase):
    def test_macrs_basis_and_carrying_amounts(self):
        made = calculate_asset(asset())
        self.assertEqual((made["macrs_basis"], made["current_macrs"], made["accumulated_depreciation"]),
                         ("10000.00", "2000.00", "2000.00"))
        self.assertEqual(made["form_4562_candidates"], {"line_14": "0.00", "line_17": "0.00"})
        self.assertEqual(made["status"], "active")

    def test_section_179_and_special_allowance_lower_the_basis(self):
        made = calculate_asset(asset(special_allowance="4000.00", section_179="1000.00", book_depreciation="1500.00"))
        self.assertEqual(made["macrs_basis"], "5000.00")
        self.assertEqual(made["current_macrs"], "1000.00")           # 20% of 5,000.00
        self.assertEqual(made["accumulated_depreciation"], "6000.00")  # 4,000 + 1,000 + 1,000
        self.assertEqual(made["adjusted_basis"], "4000.00")
        self.assertEqual(made["book_depreciation"], "1500.00")
        self.assertEqual(made["form_4562_candidates"], {"line_14": "4000.00", "line_17": "0.00"})

    def test_prior_year_asset_uses_line_17(self):
        made = calculate_asset(asset(placed_in_service="2023-02-15", prior_depreciation="5200.00"))
        self.assertEqual(made["current_macrs"], "1920.00")           # year 3, 19.20% of 10,000.00
        self.assertEqual(made["accumulated_depreciation"], "7120.00")
        self.assertEqual(made["adjusted_basis"], "2880.00")
        self.assertEqual(made["form_4562_candidates"], {"line_14": "0.00", "line_17": "1920.00"})

    def test_placed_after_the_year_is_not_placed(self):
        made = calculate_asset(asset(placed_in_service="2026-03-01"))
        self.assertEqual((made["status"], made["current_macrs"], made["adjusted_basis"]),
                         ("not_placed", "0.00", "10000.00"))

    def test_business_use_lowers_the_business_cost(self):
        made = calculate_asset(asset(business_use_percent=60))
        self.assertEqual((made["business_cost"], made["current_macrs"]), ("6000.00", "1200.00"))


class Dispositions(unittest.TestCase):
    def test_pub_544_half_year_sale_example(self):
        # Pub. 544 (2025) example: 2023 MACRS 2,000; 2024 3,200; 2025 (year of sale) 960 = 19.20% x 10,000 x 0.5.
        made = calculate_asset(truck())
        self.assertEqual(made["current_macrs"], "960.00")
        self.assertEqual(made["accumulated_depreciation"], "6160.00")
        self.assertEqual(made["adjusted_basis"], "3840.00")
        d = made["disposition"]
        self.assertEqual((d["depreciation_allowed"], d["gain_or_loss"], d["ordinary_recapture"], d["section_1231_gain"]),
                         ("6160.00", "3160.00", "3160.00", "0.00"))
        self.assertEqual((d["form_4797_line_13"], d["form_4797_line_6"], d["routed"]), ("3160.00", "0.00", True))
        self.assertEqual(made["form_4562_candidates"], {"line_14": "0.00", "line_17": "960.00"})

    def test_mid_quarter_disposal_uses_the_disposal_quarter_fraction(self):
        # 7-year Q1 property placed 2022-02-15: 2025 is recovery year 4, 10.93% of 100,000 = 10,930.
        expected = {"02-15": "1366.25", "05-15": "4098.75", "08-15": "6831.25", "11-15": "9563.75"}
        for day, amount in expected.items():
            with self.subTest(day=day):
                made = calculate_asset(asset(placed_in_service="2022-02-15", cost="100000.00", recovery_years=7,
                                             convention="Q1", prior_depreciation="0.00", disposed=f"2025-{day}",
                                             proceeds="0", recapture_section="1245", reviewed=True))
                self.assertEqual(made["current_macrs"], amount)

    def test_section_1245_gain_is_limited_to_depreciation(self):
        made = calculate_asset(asset(placed_in_service="2024-03-01", prior_depreciation="2000.00",
                                     disposed="2025-06-01", proceeds="12000.00", expense_of_sale="500.00",
                                     recapture_section="1245", reviewed=True))
        d = made["disposition"]
        self.assertEqual((made["current_macrs"], d["depreciation_allowed"], d["gain_or_loss"]),
                         ("1600.00", "3600.00", "5100.00"))
        self.assertEqual((d["ordinary_recapture"], d["section_1231_gain"], d["routed"]), ("3600.00", "1500.00", True))
        self.assertEqual((d["form_4797_line_13"], d["form_4797_line_6"]), ("3600.00", "1500.00"))
        self.assertEqual(d["lines"]["25b"], "3600.00")

    def test_section_1250_straight_line_disposal(self):
        made = calculate_asset(asset(description="Building", placed_in_service="2020-01-01", cost="100000.00",
                                     recovery_years=15, prior_depreciation="37680.00", disposed="2025-06-01",
                                     proceeds="80000.00", recapture_section="1250", detail=DETAIL_1250, reviewed=True))
        d = made["disposition"]
        self.assertEqual(made["current_macrs"], "3115.00")           # year 6 6.23% x 100,000 x 0.5
        self.assertEqual((d["depreciation_allowed"], d["gain_or_loss"]), ("40795.00", "20795.00"))
        self.assertEqual((d["ordinary_recapture"], d["section_1231_gain"]), ("0.00", "20795.00"))
        self.assertEqual((d["form_4797_line_13"], d["form_4797_line_6"]), ("0.00", "20795.00"))
        self.assertIn("Schedule D line 19", d["review_note"])

    def test_section_1250_additional_depreciation_recapture(self):
        detail = dict(DETAIL_1250, straight_line=False, line_26a="1000.00")
        made = calculate_asset(asset(description="Building", placed_in_service="2020-01-01", cost="100000.00",
                                     recovery_years=15, prior_depreciation="37680.00", disposed="2025-06-01",
                                     proceeds="80000.00", recapture_section="1250", detail=detail, reviewed=True))
        d = made["disposition"]
        self.assertEqual((d["ordinary_recapture"], d["section_1231_gain"]), ("1000.00", "19795.00"))
        self.assertEqual((d["form_4797_line_13"], d["form_4797_line_6"]), ("1000.00", "19795.00"))

    def test_loss_keeps_macrs_but_is_not_routed_to_4797_lines(self):
        made = calculate_asset(truck(proceeds="1000.00"))
        d = made["disposition"]
        self.assertEqual(made["current_macrs"], "960.00")
        self.assertEqual(d["gain_or_loss"], "-2840.00")
        self.assertFalse(d["routed"])
        self.assertEqual(d["reason"], "loss")
        self.assertIsNone(d["form_4797_line_13"])
        self.assertIsNone(d["form_4797_line_6"])
        self.assertEqual(made["form_4562_candidates"]["line_17"], "960.00")

    def test_short_term_gain_is_not_routed(self):
        made = calculate_asset(asset(placed_in_service="2024-03-01", prior_depreciation="2000.00",
                                     disposed="2025-02-01", proceeds="10000.00", recapture_section="1245", reviewed=True))
        d = made["disposition"]
        self.assertEqual(d["gain_or_loss"], "3600.00")
        self.assertFalse(d["routed"])
        self.assertEqual(d["reason"], "held one year or less")

    def test_disposal_requires_review_and_prior_depreciation(self):
        with self.assertRaises(ValueError) as caught:
            calculate_asset(truck(reviewed=None))
        self.assertIn("mark the disposal reviewed", str(caught.exception))
        row = truck()
        row.pop("prior_depreciation")
        with self.assertRaises(ValueError) as caught:
            calculate_asset(row)
        self.assertIn("prior years", str(caught.exception))

    def test_same_year_disposal_and_partial_business_use_refused(self):
        with self.assertRaises(ValueError) as caught:
            calculate_asset(asset(disposed="2025-09-01", proceeds="9000.00", recapture_section="1245",
                                  reviewed=True, prior_depreciation="0.00"))
        self.assertIn("same-year", str(caught.exception))
        with self.assertRaises(ValueError) as caught:
            calculate_asset(truck(business_use_percent=50, prior_depreciation="0.00"))
        self.assertIn("less than 100% business use", str(caught.exception))

    def test_1250_needs_reviewed_detail(self):
        with self.assertRaises(ValueError) as caught:
            calculate_asset(truck(recapture_section="1250", detail={}))
        self.assertIn("Section 1250 detail", str(caught.exception))


class Ledger(unittest.TestCase):
    def test_build_sums_form_lines_and_totals(self):
        made = build_ledger([
            asset(description="New machine", special_allowance="1000.00"),
            truck(),
        ])
        self.assertEqual(made["form_4562"], {"line_14": "1000.00", "line_17": "960.00"})
        self.assertEqual(made["form_4797"], {"line_6": "0.00", "line_13": "3160.00"})
        self.assertEqual(made["totals"]["current_macrs"], "2760.00")     # 1,800 new (20% of 9,000) + 960 truck
        self.assertEqual(made["totals"]["ordinary_recapture"], "3160.00")
        self.assertEqual(made["totals"]["gain_or_loss"], "3160.00")
        self.assertIn("ADS", made["not_built"])
        self.assertEqual(len(made["assets"]), 2)

    def test_build_accepts_provisional_2026_with_2025_rules_and_warns(self):
        made = build_ledger([asset()], tax_year=2026)
        self.assertTrue(made["provisional_2026"])
        self.assertEqual(made["provisional_sources"], ["f4562", "f4797"])
        self.assertEqual(made["rules_tax_year"], 2025)
        self.assertIn("PROVISIONAL 2026", made["unverified"])
        self.assertIn("CHANGE WHEN FINAL 2026 SOURCES POST", made["unverified"])
        self.assertEqual(made["assets"][0]["tax_year"], 2026)
        self.assertTrue(made["assets"][0]["provisional_2026"])
        self.assertFalse(made["assets"][0]["can_file"])

    def test_build_refuses_unknown_year_and_unknown_field(self):
        with self.assertRaises(ValueError):
            build_ledger([asset()], tax_year=2027)
        with self.assertRaises(ValueError) as caught:
            calculate_asset(asset(extra_field="x"))
        self.assertIn("Unknown field", str(caught.exception))

    def test_ads_method_refused(self):
        with self.assertRaises(ValueError) as caught:
            calculate_asset(asset(method="ADS"))
        self.assertIn("ADS is not built", str(caught.exception))

    def test_disposal_fields_without_a_disposal_are_refused(self):
        with self.assertRaises(ValueError):
            calculate_asset(asset(proceeds="100.00"))
        with self.assertRaises(ValueError):
            calculate_asset(asset(recapture_section="1245"))


if __name__ == "__main__":
    unittest.main()
