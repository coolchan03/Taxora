"""Fixed-asset ledger: Publication 946 (2025) ADS and mid-month real property.

Hand-checked against the pinned Publication 946 (2025), SHA-256
07fadfb2a6ee34767d77b9a2d3a28413c4afa2d0bd2f0488fd6a4b1b9b5904c4:
- Chapter 4, Example 1 (Table A-7a): $100,000 nonresidential real property placed in service
  in March: $2,033 first year, $2,564 in years 2 and 3.
- Chapter 4, Example 2 / Table A-6: $100,000 residential rental property placed in service
  July 2, 2023: full year 3 is $3,636; sold March 2, 2025, 2.5/12 of $3,636 is $757.50.
- Table A-8 half-year straight-line ADS: 5-year property is 10%, 20%, 20%, 20%, 20%, 10%.
- Tables A-9 to A-12 mid-quarter straight-line ADS: 5-year property in the first quarter is
  17.5%, 20%, 20%, 20%, 20%, 2.5%.
- Tables A-13 and A-13a: 30-year residential ADS and 40-year nonresidential ADS.
"""
import unittest
from decimal import Decimal

from taxora.fixed_asset_ledger import calculate_asset, build_ledger


def personal(**changes):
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


def building(kind="nonresidential_real", **changes):
    row = {
        "description": "Synthetic building",
        "placed_in_service": "2025-03-08",
        "cost": "100000.00",
        "business_use_percent": 100,
        "property_kind": kind,
    }
    row.update(changes)
    return row


DETAIL_1250 = {"straight_line": True, "residential_rental": True, "line_26a": "0",
               "applicable_percentage": "100", "line_26d": "0"}


class AdsPersonalProperty(unittest.TestCase):
    def test_five_year_half_year_follows_table_a8(self):
        # $10,000 over 5 ADS years, half-year: 10%, 20%, 20%, 20%, 20%, 10%.
        expected = ["1000.00", "2000.00", "2000.00", "2000.00", "2000.00", "1000.00"]
        prior = Decimal("0.00")
        for recovery_year, amount in enumerate(expected, 1):
            with self.subTest(recovery_year=recovery_year):
                placed = 2025 - recovery_year + 1
                made = calculate_asset(personal(
                    placed_in_service=f"{placed}-03-01", method="ADS", ads_recovery_years=5,
                    prior_depreciation=f"{prior:.2f}" if recovery_year > 1 else None))
                self.assertEqual(made["method"], "ADS")
                self.assertEqual(made["convention"], "half_year")
                self.assertEqual(made["ads_recovery_years"], 5)
                self.assertEqual(made["current_macrs"], amount)
                self.assertEqual(made["accumulated_depreciation"], f"{prior + Decimal(amount):.2f}")
                prior += Decimal(amount)

    def test_twelve_year_half_year_first_middle_and_last_year(self):
        row = personal(cost="12000.00", placed_in_service="2025-03-01", method="ADS",
                       ads_recovery_years=12)
        self.assertEqual(calculate_asset(row)["current_macrs"], "500.00")
        middle = calculate_asset(dict(row, placed_in_service="2024-03-01", prior_depreciation="500.00"))
        self.assertEqual(middle["current_macrs"], "1000.00")
        last = calculate_asset(dict(row, placed_in_service="2013-03-01", prior_depreciation="11500.00"))
        self.assertEqual(last["current_macrs"], "500.00")
        self.assertEqual(last["adjusted_basis"], "0.00")

    def test_first_quarter_mid_quarter_follows_table_a9(self):
        expected = ["1750.00", "2000.00", "2000.00", "2000.00", "2000.00", "250.00"]
        prior = Decimal("0.00")
        for recovery_year, amount in enumerate(expected, 1):
            with self.subTest(recovery_year=recovery_year):
                placed = 2025 - recovery_year + 1
                made = calculate_asset(personal(
                    placed_in_service=f"{placed}-02-15", convention="Q1", method="ADS",
                    ads_recovery_years=5,
                    prior_depreciation=f"{prior:.2f}" if recovery_year > 1 else None))
                self.assertEqual((made["method"], made["convention"]), ("ADS", "mid_quarter_q1"))
                self.assertEqual(made["current_macrs"], amount)
                prior += Decimal(amount)

    def test_fourth_quarter_first_year_fraction(self):
        # Table A-12: 5-year property placed in the fourth quarter gets 2.5% in year 1.
        made = calculate_asset(personal(placed_in_service="2025-11-15", convention="Q4",
                                        method="ADS", ads_recovery_years=5))
        self.assertEqual(made["current_macrs"], "250.00")

    def test_ads_period_can_be_given_without_the_gds_class(self):
        row = personal(method="ADS", ads_recovery_years=4, placed_in_service="2025-03-01")
        row.pop("recovery_years")
        made = calculate_asset(row)
        self.assertEqual((made["method"], made["recovery_years"], made["ads_recovery_years"]),
                         ("ADS", 4, 4))
        self.assertEqual(made["current_macrs"], "1250.00")       # 12.5% first year of 4 years

    def test_supported_ads_periods_and_refused_period(self):
        for period, first_year in ((3, "1666.67"), (4, "1250.00"), (6, "833.33"),
                                   (7, "714.29"), (10, "500.00"), (15, "333.33"),
                                   (20, "250.00")):
            with self.subTest(period=period):
                made = calculate_asset(personal(method="ADS", ads_recovery_years=period))
                self.assertEqual(made["current_macrs"], first_year)
        with self.assertRaisesRegex(ValueError, "not in Publication 946"):
            calculate_asset(personal(method="ADS", ads_recovery_years="14.25"))
        with self.assertRaisesRegex(ValueError, "ads_recovery_years"):
            calculate_asset(personal(method="ADS"))
        with self.assertRaisesRegex(ValueError, "applies only with method ADS"):
            calculate_asset(personal(method="GDS", ads_recovery_years=5))

    def test_section_179_lowers_ads_basis_and_special_allowance_is_refused(self):
        made = calculate_asset(personal(method="ADS", ads_recovery_years=5, section_179="2000.00"))
        self.assertEqual((made["macrs_basis"], made["current_macrs"], made["accumulated_depreciation"]),
                         ("8000.00", "800.00", "2800.00"))
        with self.assertRaisesRegex(ValueError, "not allowed with ADS"):
            calculate_asset(personal(method="ADS", ads_recovery_years=5, special_allowance="100.00"))

    def test_ads_disposal_uses_the_disposal_quarter_fraction(self):
        # Placed 2022-02-15 in Q1: 2025 is recovery year 4 (20% = $2,000). Sold May 15 in Q2,
        # so the disposal-year fraction is 37.5%: $750. Prior allowed = 1,750 + 2,000 + 2,000.
        made = calculate_asset(personal(
            description="Truck", placed_in_service="2022-02-15", convention="Q1", method="ADS",
            ads_recovery_years=5, prior_depreciation="5750.00", disposed="2025-05-15",
            proceeds="5000.00", recapture_section="1245", reviewed=True))
        d = made["disposition"]
        self.assertEqual(made["current_macrs"], "750.00")
        self.assertEqual((d["depreciation_allowed"], d["adjusted_basis"], d["gain_or_loss"]),
                         ("6500.00", "3500.00", "1500.00"))
        self.assertEqual((d["ordinary_recapture"], d["form_4797_line_13"]), ("1500.00", "1500.00"))
        self.assertTrue(d["routed"])

    def test_ads_uses_2025_rules_in_the_provisional_2026_path(self):
        made = build_ledger([personal(placed_in_service="2026-03-01", method="ADS",
                                      ads_recovery_years=5)], tax_year=2026)
        self.assertTrue(made["provisional_2026"])
        self.assertEqual(made["rules_tax_year"], 2025)
        self.assertIn("PROVISIONAL 2026", made["unverified"])
        asset = made["assets"][0]
        self.assertEqual((asset["method"], asset["current_macrs"], asset["rules_tax_year"]),
                         ("ADS", "1000.00", 2025))
        self.assertFalse(asset["can_file"])


class MidMonthRealProperty(unittest.TestCase):
    def test_pub_946_example_1_nonresidential_39_year(self):
        # $100,000 placed in service March 8: 2.033% = $2,033; years 2 and 3 = 2.564% = $2,564.
        year1 = calculate_asset(building())
        self.assertEqual((year1["property_kind"], year1["recovery_years"], year1["convention"],
                          year1["method"], year1["current_macrs"]),
                         ("nonresidential_real", 39, "mid_month", "GDS", "2033.00"))
        year2 = calculate_asset(building(placed_in_service="2024-03-08", prior_depreciation="2033.00"))
        self.assertEqual((year2["current_macrs"], year2["adjusted_basis"]), ("2564.00", "95403.00"))
        year3 = calculate_asset(building(placed_in_service="2023-03-08", prior_depreciation="4597.00"))
        self.assertEqual((year3["current_macrs"], year3["accumulated_depreciation"]), ("2564.00", "7161.00"))

    def test_infers_real_property_from_a_27_5_year_recovery_period(self):
        row = personal(description="Duplex", cost="100000.00", recovery_years=27.5, convention="MM",
                       placed_in_service="2025-03-01")
        made = calculate_asset(row)
        self.assertEqual((made["property_kind"], made["recovery_years"], made["current_macrs"]),
                         ("residential_rental", 27.5, "2879.00"))

    def test_pub_946_example_2_residential_full_year_and_disposal(self):
        # $100,000 placed in service July 2, 2023. In 2025 (year 3) the full year is 3.636% = $3,636.
        active = calculate_asset(building("residential_rental", placed_in_service="2023-07-02",
                                          prior_depreciation="5303.00"))
        self.assertEqual((active["recovery_years"], active["current_macrs"]), (27.5, "3636.00"))
        # Sold March 2, 2025: 2.5 months of use / 12 = $757.50.
        sold = calculate_asset(building(
            "residential_rental", placed_in_service="2023-07-02", prior_depreciation="5303.00",
            disposed="2025-03-02", proceeds="120000.00", recapture_section="1250",
            detail=DETAIL_1250, reviewed=True))
        d = sold["disposition"]
        self.assertEqual(sold["current_macrs"], "757.50")
        self.assertEqual((d["depreciation_allowed"], d["adjusted_basis"], d["gain_or_loss"]),
                         ("6060.50", "93939.50", "26060.50"))
        self.assertEqual((d["ordinary_recapture"], d["section_1231_gain"], d["routed"]),
                         ("0.00", "26060.50", True))
        self.assertEqual((d["form_4797_line_13"], d["form_4797_line_6"]), ("0.00", "26060.50"))

    def test_final_recovery_year_takes_the_remaining_basis(self):
        # 27.5-year residential, July 1997: 2025 is recovery year 29, the final partial year.
        last = calculate_asset(building("residential_rental", placed_in_service="1997-07-02",
                                        prior_depreciation="99839.00"))
        self.assertEqual((last["current_macrs"], last["accumulated_depreciation"],
                          last["adjusted_basis"]), ("161.00", "100000.00", "0.00"))

    def test_residential_ads_30_year_table_a13(self):
        year1 = calculate_asset(building("residential_rental", method="ADS",
                                         placed_in_service="2025-07-01"))
        self.assertEqual((year1["method"], year1["recovery_years"], year1["convention"],
                          year1["current_macrs"]),
                         ("ADS", 30, "mid_month", "1528.00"))
        year2 = calculate_asset(building("residential_rental", method="ADS",
                                         placed_in_service="2024-07-01", prior_depreciation="1528.00"))
        self.assertEqual((year2["current_macrs"], year2["ads_recovery_years"]), ("3333.00", 30))
        # Placed July 1995: 2025 is recovery year 31, the final partial year (1.815%).
        last = calculate_asset(building("residential_rental", method="ADS",
                                        placed_in_service="1995-07-01", prior_depreciation="98185.00"))
        self.assertEqual((last["current_macrs"], last["adjusted_basis"]), ("1815.00", "0.00"))

    def test_nonresidential_ads_40_year_table_a13a(self):
        year1 = calculate_asset(building(method="ADS", placed_in_service="2025-01-15"))
        self.assertEqual((year1["method"], year1["recovery_years"], year1["convention"],
                          year1["current_macrs"]),
                         ("ADS", 40, "mid_month", "2396.00"))
        year2 = calculate_asset(building(method="ADS", placed_in_service="2024-01-15",
                                         prior_depreciation="2396.00"))
        self.assertEqual(year2["current_macrs"], "2500.00")
        year3 = calculate_asset(building(method="ADS", placed_in_service="2023-01-15",
                                         prior_depreciation="4896.00"))
        self.assertEqual(year3["current_macrs"], "2500.00")

    def test_mid_month_real_property_refusals(self):
        with self.assertRaisesRegex(ValueError, "mid-month convention"):
            calculate_asset(building(convention="HY"))
        with self.assertRaisesRegex(ValueError, "mid-month convention"):
            calculate_asset(building("residential_rental", convention="Q1"))
        with self.assertRaisesRegex(ValueError, "uses 39 years under GDS"):
            calculate_asset(building(recovery_years=15))
        with self.assertRaisesRegex(ValueError, "uses 27.5 years under GDS"):
            calculate_asset(building("residential_rental", recovery_years=30))
        with self.assertRaisesRegex(ValueError, "uses 30 years under ADS"):
            calculate_asset(building("residential_rental", method="ADS", recovery_years=27.5))
        with self.assertRaisesRegex(ValueError, "uses 30 ADS years"):
            calculate_asset(building("residential_rental", method="ADS", ads_recovery_years=40))
        with self.assertRaisesRegex(ValueError, "Real property is not section 179"):
            calculate_asset(building(section_179="100.00"))
        with self.assertRaisesRegex(ValueError, "not figured for real property"):
            calculate_asset(building(special_allowance="100.00"))
        with self.assertRaisesRegex(ValueError, "Listed property applies only to personal"):
            calculate_asset(building(listed_property={"passenger_automobile": False,
                                                      "qualified_business_pct": "100"}))
        with self.assertRaisesRegex(ValueError, "Real property is section 1250"):
            calculate_asset(building(
                "residential_rental", placed_in_service="2023-07-02", prior_depreciation="5303.00",
                disposed="2025-03-02", proceeds="120000.00", recapture_section="1245",
                detail=DETAIL_1250, reviewed=True))
        with self.assertRaisesRegex(ValueError, "mid-month convention applies only to real property"):
            calculate_asset(personal(convention="MM"))
        with self.assertRaisesRegex(ValueError, "Use personal, residential_rental or nonresidential_real"):
            calculate_asset(building(property_kind="land"))


class LedgerIntegration(unittest.TestCase):
    def test_ledger_totals_ads_and_mid_month_and_reports_open_limits(self):
        made = build_ledger([
            personal(method="ADS", ads_recovery_years=5),
            building(),
        ])
        self.assertEqual(made["totals"]["current_macrs"], "3033.00")   # 1,000 ADS + 2,033 building
        self.assertEqual([(a["method"], a["convention"]) for a in made["assets"]],
                         [("ADS", "half_year"), ("GDS", "mid_month")])
        self.assertNotIn("ADS", made["not_built"])
        self.assertNotIn("mid-month real property", made["not_built"])
        self.assertNotIn("section 280F recapture", made["not_built"])
        self.assertNotIn("section 179 recapture", made["not_built"])
        self.assertNotIn("dispositions with less than 100% business use", made["not_built"])
        self.assertEqual(made["not_built"], ["state schedules for states other than PA"])
        self.assertEqual(made["state_schedules"], [])
        self.assertIn("A-13a", made["source"])


if __name__ == "__main__":
    unittest.main()
