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

    def test_same_year_disposal_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            calculate_asset(asset(disposed="2025-09-01", proceeds="9000.00", recapture_section="1245",
                                  reviewed=True, prior_depreciation="0.00"))
        self.assertIn("same-year", str(caught.exception))

    def test_partial_use_disposal_is_figured_on_the_business_part(self):
        made = calculate_asset(asset(description="Mixed-use machine", placed_in_service="2023-02-15",
                                     business_use_percent=60, prior_depreciation="3120.00",
                                     disposed="2025-05-15", proceeds="8000.00", expense_of_sale="500.00",
                                     recapture_section="1245", reviewed=True))
        self.assertEqual((made["business_cost"], made["current_macrs"], made["accumulated_depreciation"]),
                         ("6000.00", "576.00", "3696.00"))
        d = made["disposition"]
        self.assertEqual((d["proceeds"], d["expense_of_sale"], d["gain_or_loss"]),
                         ("4800.00", "300.00", "2196.00"))
        self.assertEqual((d["ordinary_recapture"], d["section_1231_gain"]), ("2196.00", "0.00"))
        self.assertEqual((d["total_proceeds"], d["total_expense_of_sale"], d["business_use_percent"]),
                         ("8000.00", "500.00", 60))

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
        self.assertNotIn("ADS", made["not_built"])
        self.assertNotIn("mid-month real property", made["not_built"])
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

    def test_ads_method_needs_reviewed_ads_period(self):
        with self.assertRaises(ValueError) as caught:
            calculate_asset(asset(method="ADS"))
        self.assertIn("ads_recovery_years", str(caught.exception))

    def test_disposal_fields_without_a_disposal_are_refused(self):
        with self.assertRaises(ValueError):
            calculate_asset(asset(proceeds="100.00"))
        with self.assertRaises(ValueError):
            calculate_asset(asset(recapture_section="1245"))


class Section179PartI(unittest.TestCase):
    def test_phase_out_and_business_income_limit_set_allowed_and_carryover(self):
        # 2025 Form 4562 Part I lines 1-13. Cost 10,000; elected 8,000; total section 179
        # property 4,500,000 phases the $2,500,000 maximum down by $500,000 to $2,000,000;
        # business income of $5,000 limits the deduction to $5,000 and carries $3,000 forward.
        made = build_ledger(
            [asset(cost="10000.00", section_179="8000.00")],
            section_179_inputs={"total_cost": "4500000.00", "business_income": "5000.00"},
        )
        lines = made["section_179_part_i"]["lines"]
        self.assertEqual(lines, {
            "1": "2500000.00", "2": "4500000.00", "3": "4000000.00", "4": "500000.00",
            "5": "2000000.00", "7": "0.00", "8": "8000.00", "9": "8000.00",
            "10": "0.00", "11": "5000.00", "12": "5000.00", "13": "3000.00",
        })
        self.assertEqual(made["assets"][0]["macrs_basis"], "2000.00")
        self.assertEqual(made["assets"][0]["current_macrs"], "400.00")
        self.assertEqual(made["totals"]["section_179"], "8000.00")
        self.assertEqual(made["totals"]["section_179_allowed"], "5000.00")
        self.assertEqual(made["totals"]["section_179_carryover"], "3000.00")
        self.assertEqual(made["section_179_part_i"]["rule_tax_year"], 2025)
        self.assertNotIn("section 179 Part I limitation", made["not_built"])

    def test_prior_year_carryover_is_added_before_the_business_income_limit(self):
        made = build_ledger(
            [asset(cost="10000.00", section_179="8000.00")],
            section_179_inputs={"total_cost": "10000.00", "business_income": "9000.00",
                                 "carryover_in": "2000.00"},
        )
        lines = made["section_179_part_i"]["lines"]
        self.assertEqual((lines["5"], lines["8"], lines["9"], lines["10"], lines["11"], lines["12"], lines["13"]),
                         ("2500000.00", "8000.00", "8000.00", "2000.00", "9000.00", "9000.00", "1000.00"))

    def test_section_179_inputs_are_required_and_total_cost_must_cover_elected_property(self):
        with self.assertRaisesRegex(ValueError, "needs reviewed Part I inputs"):
            build_ledger([asset(section_179="8000.00")])
        with self.assertRaisesRegex(ValueError, "cannot be less than the cost of the elected property"):
            build_ledger([asset(cost="10000.00", section_179="8000.00")],
                         section_179_inputs={"total_cost": "5000.00", "business_income": "9000.00"})
        with self.assertRaisesRegex(ValueError, "Enter the reviewed business income limitation"):
            build_ledger([asset(section_179="100.00")],
                         section_179_inputs={"total_cost": "10000.00"})
        with self.assertRaisesRegex(ValueError, "Section 179 applies only to property placed in service in the tax year"):
            calculate_asset(asset(placed_in_service="2023-02-15", section_179="100.00"))

    def test_2026_provisional_uses_2026_limits_and_stays_marked(self):
        made = build_ledger(
            [asset(placed_in_service="2026-03-01", cost="10000.00", section_179="8000.00")],
            tax_year=2026,
            section_179_inputs={"total_cost": "4500000.00", "business_income": "5000.00"},
        )
        self.assertTrue(made["provisional_2026"])
        self.assertFalse(made["can_file"])
        self.assertEqual(made["section_179_part_i"]["rule_tax_year"], 2026)
        part = made["section_179_part_i"]
        self.assertFalse(part["can_efile"])
        self.assertEqual(part["lines"]["1"], "2560000.00")
        self.assertEqual(part["lines"]["3"], "4090000.00")
        self.assertEqual(part["lines"]["4"], "410000.00")
        self.assertEqual(part["lines"]["5"], "2150000.00")
        self.assertEqual(part["lines"]["12"], "5000.00")
        self.assertEqual(part["lines"]["13"], "3000.00")
        self.assertTrue(made["assets"][0]["provisional_2026"])
        self.assertFalse(made["assets"][0]["can_file"])


class ListedProperty(unittest.TestCase):
    def car(self, **changes):
        row = asset(description="Sedan", placed_in_service="2025-03-01", cost="40000.00",
                    business_use_percent=80, listed_property={"passenger_automobile": True,
                                                                   "qualified_business_pct": "80"})
        row.update(changes)
        return row

    def test_first_year_listed_property_uses_part_v_section_a(self):
        made = calculate_asset(self.car())
        self.assertEqual(made["macrs_basis"], "32000.00")
        self.assertEqual(made["current_macrs"], "6400.00")          # 20% x 32,000; below the cap
        self.assertEqual(made["form_4562_candidates"], {"line_14": "0.00", "line_17": "0.00"})
        lp = made["listed_property"]
        self.assertEqual((lp["status"], lp["line25"], lp["line28"], lp["line29"]),
                         ("first_year", "0.00", "6400.00", "0.00"))
        self.assertEqual(lp["row"]["h"], "6400.00")
        self.assertNotIn("listed-property annual limits", build_ledger([self.car()])["not_built"])

    def test_first_year_cap_cuts_regular_depreciation_after_section_179(self):
        # 100% business, $30,000, section 179 $10,000: regular is 20% x 20,000 = 4,000 but
        # the $12,200 no-allowance cap leaves 2,200 for column (h); line 29 is $10,000.
        made = build_ledger(
            [self.car(cost="30000.00", business_use_percent=100, section_179="10000.00",
                      listed_property={"passenger_automobile": True, "qualified_business_pct": "100"})],
            section_179_inputs={"total_cost": "30000.00", "business_income": "20000.00"},
        )
        a = made["assets"][0]
        self.assertEqual((a["macrs_basis"], a["current_macrs"], a["accumulated_depreciation"]),
                         ("20000.00", "2200.00", "12200.00"))
        self.assertEqual(a["listed_property"]["line29"], "10000.00")
        self.assertEqual(made["form_4562_part_v"]["line28"], "2200.00")
        self.assertEqual(made["form_4562_part_v"]["line29"], "10000.00")
        lines = made["section_179_part_i"]["lines"]
        self.assertEqual((lines["7"], lines["8"], lines["9"], lines["12"], lines["13"]),
                         ("10000.00", "10000.00", "10000.00", "10000.00", "0.00"))
        self.assertEqual(made["totals"]["section_179_allowed"], "10000.00")

    def test_first_year_special_allowance_must_match_reviewed_facts(self):
        facts = {"acquired_after_jan19_2025": False, "long_production_or_aircraft": False,
                 "elect_transitional": False}
        car = self.car(cost="30000.00", business_use_percent=100, special_allowance="12000.00",
                       listed_property={"passenger_automobile": True, "qualified_business_pct": "100",
                                        "special_allowance_facts": facts})
        made = calculate_asset(car)
        self.assertEqual((made["special_allowance"], made["macrs_basis"], made["current_macrs"]),
                         ("12000.00", "18000.00", "3600.00"))
        self.assertEqual(made["listed_property"]["line25"], "12000.00")
        self.assertEqual(made["form_4562_candidates"], {"line_14": "0.00", "line_17": "0.00"})
        wrong = dict(car, special_allowance="100.00")
        with self.assertRaisesRegex(ValueError, "does not match the reviewed Section A facts"):
            calculate_asset(wrong)

    def test_later_year_passenger_auto_uses_the_annual_limit(self):
        # 2023-placed 5-year HY auto in 2025: 19.20% x 80,000 = 15,360, cut to the $11,700 limit.
        made = calculate_asset(asset(description="Sedan", placed_in_service="2023-02-15", cost="80000.00",
                                     prior_depreciation="10000.00", listed_property={
                                         "passenger_automobile": True, "qualified_business_pct": "100"}))
        self.assertEqual(made["current_macrs"], "11700.00")
        self.assertEqual(made["accumulated_depreciation"], "21700.00")
        self.assertEqual(made["adjusted_basis"], "58300.00")
        self.assertEqual(made["form_4562_candidates"], {"line_14": "0.00", "line_17": "0.00"})
        self.assertEqual(made["listed_property"]["status"], "later_year")
        self.assertEqual(made["listed_property"]["line28"], "11700.00")
        ledger = build_ledger([asset(description="Sedan", placed_in_service="2023-02-15", cost="80000.00",
                                     prior_depreciation="10000.00", listed_property={
                                         "passenger_automobile": True, "qualified_business_pct": "100"})])
        self.assertEqual(ledger["form_4562_part_v"]["line28"], "11700.00")
        self.assertEqual(ledger["form_4562_part_v"]["line29"], "0.00")

    def test_adjusted_later_year_basis_and_ads_method_go_through_the_listed_module(self):
        made = calculate_asset(asset(description="Used car", placed_in_service="2023-02-15", cost="80000.00",
                                     business_use_percent=40, prior_depreciation="10000.00",
                                     listed_property={"passenger_automobile": True, "qualified_business_pct": "40"}))
        # 40% business use: business basis 32,000, ADS 5-year straight line in year 3 = 6,400;
        # the 2025 limit for a 2023-placed auto is 11,700 x 40% = 4,680, so column (h) is 4,680.
        self.assertEqual(made["method"], "ADS")
        self.assertEqual(made["current_macrs"], "4680.00")
        self.assertEqual(made["listed_property"]["row"]["g"], "S/L-HY")

    def test_listed_property_2026_provisional_and_disposals_are_refused(self):
        with self.assertRaisesRegex(ValueError, "not wired into the provisional 2026 path"):
            calculate_asset(self.car(placed_in_service="2026-03-01"), tax_year=2026)
        with self.assertRaisesRegex(ValueError, "listed-property disposal"):
            calculate_asset(truck(listed_property={"passenger_automobile": True,
                                                    "qualified_business_pct": "100"}))

    def test_unknown_listed_property_field_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Unknown listed-property field"):
            calculate_asset(self.car(listed_property={"passenger_automobile": True,
                                                       "qualified_business_pct": "80", "extra": 1}))


class ListedPropertyRecapture(unittest.TestCase):
    def truck(self, **changes):
        row = asset(description="Pickup truck", placed_in_service="2021-06-01", cost="18000.00",
                    business_use_percent=100, recovery_years=5, convention="HY",
                    prior_depreciation="16618.00", listed_property={
                        "passenger_automobile": False, "truck_or_van": True,
                        "qualified_business_pct": "50", "method": "MACRS", "ads_recovery_years": 5})
        row.update(changes)
        return row

    def test_pub_946_ellen_rye_truck_recapture(self):
        # Publication 946 (2025) chapter 5 example: cost 18,000, placed June 2021, 5-year HY;
        # prior allowed 16,618 (10,000 section 179 + 6,618 MACRS); ADS prior 2021-2024 =
        # 1,800 + 3,600 + 3,600 + 3,600 = 12,600; excess 4,018; current ADS 3,600.
        made = calculate_asset(self.truck())
        self.assertEqual((made["method"], made["current_macrs"], made["accumulated_depreciation"],
                          made["adjusted_basis"]),
                         ("ADS", "3600.00", "20218.00", "1800.00"))
        self.assertEqual(made["listed_property_recapture"], {
            "column": "section_280f_b_2", "prior_allowed": "16618.00", "recomputed_ads": "12600.00",
            "excess_depreciation": "4018.00", "line_33": "16618.00", "line_34": "12600.00",
            "line_35": "4018.00"})
        self.assertEqual(made["listed_property"]["recapture"], made["listed_property_recapture"])

    def test_ledger_adds_form_4797_part_iv_row_and_total(self):
        made = build_ledger([self.truck()])
        self.assertEqual(made["form_4797_part_iv"], [{
            "property_id": "ASSET-1", "column": "section_280f_b_2",
            "33": "16618.00", "34": "12600.00", "35": "4018.00"}])
        self.assertEqual(made["totals"]["listed_property_recapture"], "4018.00")
        self.assertEqual(made["form_4797"], {"line_6": "0.00", "line_13": "0.00"})
        self.assertEqual(made["form_4562_part_v"]["line28"], "3600.00")
        self.assertNotIn("section 280F recapture", made["not_built"])

    def test_recapture_needs_ads_period_and_prior_depreciation(self):
        row = self.truck()
        row["listed_property"].pop("ads_recovery_years")
        with self.assertRaisesRegex(ValueError, "ads_recovery_years"):
            calculate_asset(row)
        row = self.truck()
        row.pop("prior_depreciation")
        with self.assertRaisesRegex(ValueError, "prior years"):
            calculate_asset(row)
        row = self.truck()
        row["listed_property"]["ads_recovery_years"] = 14.25
        with self.assertRaisesRegex(ValueError, "ADS recovery period"):
            calculate_asset(row)

    def test_use_above_50_percent_does_not_recapture(self):
        row = self.truck(prior_depreciation="10000.00")
        row["listed_property"]["qualified_business_pct"] = "60"
        made = calculate_asset(row)
        self.assertEqual(made["method"], "GDS")
        self.assertEqual(made["current_macrs"], "2073.60")
        self.assertNotIn("listed_property_recapture", made)
        self.assertNotIn("recapture", made["listed_property"])

    def test_zero_excess_reports_no_recapture_row(self):
        row = self.truck(prior_depreciation="12000.00")
        made = calculate_asset(row)
        self.assertEqual((made["method"], made["current_macrs"], made["adjusted_basis"]),
                         ("ADS", "3600.00", "2400.00"))
        self.assertNotIn("listed_property_recapture", made)
        self.assertEqual(build_ledger([row])["form_4797_part_iv"], [])


if __name__ == "__main__":
    unittest.main()
