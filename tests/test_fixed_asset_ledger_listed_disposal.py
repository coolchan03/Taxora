"""Fixed-asset ledger listed-property disposals (2025) from pinned official sources.

Publication 463 (2025) pages 30-35, Publication 946 (2025) pages 39 and 56-57, and the 2025
Instructions for Form 4562 Part V / Form 4797 Part III and IV.
"""
import unittest

from taxora.fixed_asset_ledger import build_ledger, calculate_asset


def listed_disposal(**changes):
    row = {
        "description": "Sedan",
        "placed_in_service": "2023-02-15",
        "cost": "40000.00",
        "business_use_percent": 100,
        "recovery_years": 5,
        "convention": "HY",
        "prior_depreciation": "16000.00",
        "disposed": "2025-05-15",
        "proceeds": "25000.00",
        "expense_of_sale": "0.00",
        "recapture_section": "1245",
        "reviewed": True,
        "listed_property": {"passenger_automobile": True, "qualified_business_pct": "100",
                            "method": "MACRS"},
    }
    row.update(changes)
    return row


class ListedPropertyDisposal(unittest.TestCase):
    def test_passenger_auto_half_year_proration_and_part_iii_recapture(self):
        # 2023-placed 5-year HY auto in recovery year 3: 19.20% x 40,000 = 7,680 full year;
        # Publication 463 page 35 divides by 2 on a half-year disposition -> 3,840, below the
        # $11,700 annual limit. Prior 16,000 + 3,840 = line 22; gain 25,000 - 20,160 = 4,840.
        made = calculate_asset(listed_disposal())
        self.assertEqual((made["status"], made["method"], made["current_macrs"],
                          made["accumulated_depreciation"], made["adjusted_basis"]),
                         ("disposed", "GDS", "3840.00", "19840.00", "20160.00"))
        self.assertEqual(made["listed_property"]["line28"], "3840.00")
        self.assertEqual(made["listed_property"]["row"]["h"], "3840.00")
        self.assertEqual(made["listed_property"]["disposal"], {
            "recovery_year": 3, "full_year_depreciation": "7680.00",
            "disposal_fraction": "0.5", "passenger_limit": "11700.00",
            "prior_allowed_for_column_h": "16000.00",
        })
        d = made["disposition"]
        self.assertEqual((d["depreciation_allowed"], d["adjusted_basis"], d["gain_or_loss"],
                          d["ordinary_recapture"], d["section_1231_gain"]),
                         ("19840.00", "20160.00", "4840.00", "4840.00", "0.00"))
        self.assertEqual((d["form_4797_line_13"], d["form_4797_line_6"], d["routed"]),
                         ("4840.00", "0.00", True))
        self.assertEqual(d["listed_property"]["status"], "disposed")
        self.assertIn("Publication 463", d["review_note"])
        ledger = build_ledger([listed_disposal()])
        self.assertEqual(ledger["form_4562_part_v"]["line28"], "3840.00")
        self.assertEqual(ledger["form_4562_part_v"]["line29"], "0.00")
        self.assertEqual(ledger["form_4797"], {"line_6": "0.00", "line_13": "4840.00"})
        self.assertEqual(ledger["form_4797_part_iv"], [])

    def test_passenger_limit_reduces_but_does_not_increase_the_prorated_amount(self):
        # 19.20% x 80,000 = 15,360 full year, above the $11,700 limit. The half-year amount
        # 7,680 is below the limit, so Publication 463 page 35 leaves it at 7,680; it is not
        # cut to half of the limit (5,850).
        made = calculate_asset(listed_disposal(cost="80000.00", prior_depreciation="20000.00",
                                                proceeds="60000.00"))
        self.assertEqual(made["current_macrs"], "7680.00")
        self.assertEqual(made["listed_property"]["disposal"]["full_year_depreciation"], "15360.00")
        self.assertEqual(made["listed_property"]["disposal"]["passenger_limit"], "11700.00")
        self.assertEqual(made["disposition"]["depreciation_allowed"], "27680.00")
        self.assertEqual(made["disposition"]["gain_or_loss"], "7680.00")
        self.assertEqual(made["disposition"]["ordinary_recapture"], "7680.00")

    def test_mid_quarter_uses_the_disposition_quarter(self):
        # Placed under Q1 convention (2022); disposed 2025-05-15 in the second quarter, so
        # the year-4 full-year amount 11.01% x 10,000 = 1,101 is multiplied by 37.5% = 412.88.
        made = calculate_asset(listed_disposal(
            description="Delivery van", placed_in_service="2022-02-15", cost="10000.00",
            convention="Q1", recovery_years=5, prior_depreciation="5000.00", proceeds="6000.00",
            listed_property={"passenger_automobile": False, "qualified_business_pct": "100",
                             "method": "MACRS"}))
        self.assertEqual(made["current_macrs"], "412.88")
        self.assertEqual(made["listed_property"]["disposal"]["full_year_depreciation"], "1101.00")
        self.assertEqual(made["listed_property"]["disposal"]["disposal_fraction"], "0.375")
        self.assertEqual(made["listed_property"]["row"]["g"], "200 DB-MQ")

    def test_ads_listed_property_used_50_percent_or_less_is_prorated(self):
        # Used 40% from the start; ADS 5-year HY on the 4,000 business basis. 2025 is year 4:
        # 800 full year / 2 = 400. Line 22 = 3,200 + 400 = 3,600; the 40% business part of
        # the 2,500 proceeds is 1,000, so gain = 1,000 - 400 = 600.
        made = calculate_asset(listed_disposal(
            description="Computer", placed_in_service="2022-03-01", cost="10000.00",
            business_use_percent=40, prior_depreciation="3200.00", proceeds="2500.00",
            listed_property={"passenger_automobile": False, "qualified_business_pct": "40",
                             "method": "ADS"}))
        self.assertEqual((made["method"], made["current_macrs"], made["macrs_basis"]),
                         ("ADS", "400.00", "4000.00"))
        self.assertEqual(made["listed_property"]["row"]["g"], "S/L-HY")
        self.assertEqual(made["disposition"]["depreciation_allowed"], "3600.00")
        self.assertEqual(made["disposition"]["gain_or_loss"], "600.00")
        self.assertEqual(made["disposition"]["ordinary_recapture"], "600.00")
        self.assertNotIn("listed_property_recapture", made)

    def test_macrs_drop_to_50_percent_on_disposal_recaptures_part_iv_and_keeps_line_22_net(self):
        # Publication 946 chapter 5 example (Ellen Rye truck), disposed 2025-05-15:
        # prior allowed 16,618; ADS prior 12,600; excess recapture 4,018; 2025 ADS full year
        # 3,600 / 2 = 1,800. Line 22 = 16,618 + 1,800 - 4,018 = 14,400; basis 3,600;
        # gain 5,000 - 3,600 = 1,400 ordinary recapture on Part III.
        row = listed_disposal(
            description="Pickup truck", placed_in_service="2021-06-01", cost="18000.00",
            prior_depreciation="16618.00", proceeds="5000.00",
            listed_property={"passenger_automobile": False, "truck_or_van": True,
                             "qualified_business_pct": "50", "method": "MACRS",
                             "ads_recovery_years": 5})
        made = calculate_asset(row)
        self.assertEqual((made["method"], made["current_macrs"], made["accumulated_depreciation"],
                          made["adjusted_basis"]), ("ADS", "1800.00", "18418.00", "3600.00"))
        self.assertEqual(made["listed_property_recapture"], {
            "column": "section_280f_b_2", "prior_allowed": "16618.00", "recomputed_ads": "12600.00",
            "excess_depreciation": "4018.00", "line_33": "16618.00", "line_34": "12600.00",
            "line_35": "4018.00"})
        d = made["disposition"]
        self.assertEqual((d["depreciation_allowed"], d["adjusted_basis"], d["gain_or_loss"],
                          d["ordinary_recapture"]), ("14400.00", "3600.00", "1400.00", "1400.00"))
        self.assertEqual(d["listed_property"]["recapture_in_part_iv"], "4018.00")
        ledger = build_ledger([row])
        self.assertEqual(ledger["form_4797"], {"line_6": "0.00", "line_13": "1400.00"})
        self.assertEqual(ledger["form_4797_part_iv"], [{
            "property_id": "ASSET-1", "column": "section_280f_b_2",
            "33": "16618.00", "34": "12600.00", "35": "4018.00"}])
        self.assertEqual(ledger["totals"]["listed_property_recapture"], "4018.00")
        self.assertEqual(ledger["form_4562_part_v"]["line28"], "1800.00")

    def test_disposal_refusals_are_narrow_and_named(self):
        row = listed_disposal()
        row["listed_property"].pop("method")
        with self.assertRaisesRegex(ValueError, "needs the reviewed prior method"):
            calculate_asset(row)
        row = listed_disposal(business_use_percent=80)
        row["listed_property"]["original_business_pct"] = "100"
        with self.assertRaisesRegex(ValueError, "changed since the year placed in service"):
            calculate_asset(row)
        with self.assertRaisesRegex(ValueError, "do not use prior_section_179"):
            calculate_asset(listed_disposal(prior_section_179="1000.00",
                                            original_business_use_percent=100))
        with self.assertRaisesRegex(ValueError, "placed in service from 2004"):
            calculate_asset(listed_disposal(placed_in_service="2003-02-15"))
        row = listed_disposal(placed_in_service="2021-06-01")
        row["listed_property"] = {"passenger_automobile": False, "qualified_business_pct": "50",
                                  "method": "MACRS"}
        with self.assertRaisesRegex(ValueError, "ads_recovery_years"):
            calculate_asset(row)
        with self.assertRaisesRegex(ValueError, "same-year placed-and-disposed"):
            calculate_asset(listed_disposal(placed_in_service="2025-02-15", prior_depreciation="0.00"))
        with self.assertRaisesRegex(ValueError, "not wired into the provisional 2026 path"):
            calculate_asset(listed_disposal(disposed="2026-05-15"), tax_year=2026)


if __name__ == "__main__":
    unittest.main()
