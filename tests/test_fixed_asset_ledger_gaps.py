"""Fixed-asset ledger 2025 gap tests: section 179 recapture and partial-use disposals."""
import unittest

from taxora.fixed_asset_ledger import build_ledger, calculate_asset


def pub946_asset(**changes):
    """Publication 946 (2025) chapter 2 example: $10,000 3-year property, $5,000 section 179."""
    row = {
        "description": "Section 179 equipment",
        "placed_in_service": "2023-01-15",
        "cost": "10000.00",
        "business_use_percent": 40,
        "recovery_years": 3,
        "convention": "HY",
        "prior_section_179": "5000.00",
        "prior_depreciation": "8889.00",
    }
    row.update(changes)
    return row


def mixed_use_asset(**changes):
    row = {
        "description": "Mixed-use machine",
        "placed_in_service": "2023-02-15",
        "cost": "10000.00",
        "business_use_percent": 60,
        "recovery_years": 5,
        "convention": "HY",
        "prior_depreciation": "3120.00",
        "disposed": "2025-05-15",
        "proceeds": "8000.00",
        "expense_of_sale": "500.00",
        "recapture_section": "1245",
        "reviewed": True,
    }
    row.update(changes)
    return row


class Section179Recapture(unittest.TestCase):
    def test_pub_946_recapture_example_and_part_iv_row(self):
        # 2025 Pub. 946 example: 2023 1,666.50 + 2024 2,222.50 + 2025 (14.81% x 5,000 x 40%) 296.20 =
        # 4,185.20 recomputed; 5,000 claimed - 4,185.20 = 814.80 recapture.
        made = calculate_asset(pub946_asset())
        self.assertEqual((made["business_cost"], made["macrs_basis"], made["current_macrs"]),
                         ("10000.00", "5000.00", "296.20"))
        self.assertEqual((made["accumulated_depreciation"], made["adjusted_basis"]),
                         ("9185.20", "1629.60"))
        self.assertEqual(made["section_179_recapture"], {
            "column": "section_179", "prior_section_179": "5000.00",
            "recomputed_depreciation": "4185.20", "line_33": "5000.00",
            "line_34": "4185.20", "line_35": "814.80"})
        self.assertEqual(made["prior_section_179"], "5000.00")
        self.assertEqual(made["original_business_use_percent"], 100)
        ledger = build_ledger([pub946_asset()])
        self.assertEqual(ledger["form_4797_part_iv"], [{
            "property_id": "ASSET-1", "column": "section_179",
            "33": "5000.00", "34": "4185.20", "35": "814.80"}])
        self.assertEqual(ledger["totals"]["section_179_recapture"], "814.80")
        self.assertEqual(ledger["not_built"], ["state schedules for states other than PA"])
        self.assertEqual(ledger["state_schedules"], [])
        self.assertEqual(ledger["form_4797"], {"line_6": "0.00", "line_13": "0.00"})

    def test_recapture_requires_prior_depreciation_and_prior_year_use(self):
        row = pub946_asset()
        row.pop("prior_depreciation")
        with self.assertRaisesRegex(ValueError, "prior depreciation"):
            calculate_asset(row)
        with self.assertRaisesRegex(ValueError, "must include the prior section 179"):
            calculate_asset(pub946_asset(prior_depreciation="4000.00"))
        with self.assertRaisesRegex(ValueError, "placed in service in a prior year"):
            calculate_asset(pub946_asset(placed_in_service="2025-01-15", prior_depreciation="0.00"))
        with self.assertRaisesRegex(ValueError, "falls to 50% or less"):
            calculate_asset(pub946_asset(business_use_percent=60))
        with self.assertRaisesRegex(ValueError, "more than 50%"):
            calculate_asset(pub946_asset(original_business_use_percent=50))

    def test_disposal_and_listed_property_use_other_recapture_rules(self):
        # Publication 946 (2025) chapter 2: on a sale, exchange or disposition the section
        # 179 deduction is recaptured under section 1245 in Part III, not Part IV.  With a
        # full-business-use disposal the prior section 179 is in line 22 depreciation allowed.
        sold = pub946_asset(business_use_percent=100, disposed="2025-05-15", proceeds="7000.00",
                            expense_of_sale="0.00", recapture_section="1245", reviewed=True)
        made = calculate_asset(sold)
        d = made["disposition"]
        self.assertEqual((d["depreciation_allowed"], d["gain_or_loss"], d["ordinary_recapture"]),
                         ("9259.25", "6259.25", "6259.25"))
        self.assertEqual(d["section_179_recapture"], {
            "column": "part_iii_section_1245", "prior_section_179": "5000.00",
            "depreciation_allowed": "9259.25", "ordinary_recapture": "6259.25",
            "recaptured_from_section_179": "5000.00"})
        ledger = build_ledger([sold])
        self.assertEqual(ledger["form_4797"], {"line_6": "0.00", "line_13": "6259.25"})
        self.assertEqual(ledger["form_4797_part_iv"], [])
        with self.assertRaisesRegex(ValueError, "same business-use percentage"):
            calculate_asset(pub946_asset(disposed="2025-05-15", proceeds="1000.00",
                                         recapture_section="1245", reviewed=True))
        with self.assertRaisesRegex(ValueError, "section 280F\\(b\\)\\(2\\)"):
            calculate_asset(pub946_asset(listed_property={"passenger_automobile": False,
                                                          "qualified_business_pct": "40"}))

    def test_zero_recapture_after_the_recovery_period_adds_no_part_iv_row(self):
        # Placed 2021 3-year HY: by 2025 all three recovery-year percentages total 100% of the
        # $5,000 section 179 amount, so line 34 is $5,000 and line 35 is zero.
        row = pub946_asset(placed_in_service="2021-01-15", business_use_percent=40,
                           prior_depreciation="5000.00")
        made = calculate_asset(row)
        self.assertNotIn("section_179_recapture", made)
        self.assertEqual(made["current_macrs"], "0.00")
        self.assertEqual(made["adjusted_basis"], "5000.00")
        self.assertEqual(build_ledger([row])["form_4797_part_iv"], [])

    def test_original_partial_business_use_sets_the_remaining_basis(self):
        # Placed at 80% business, $5,000 section 179, 3-year HY, now 40%: original business cost
        # is 8,000; remaining basis 3,000; prior MACRS rows on 3,000 are 999.90 and 1,333.50.
        row = pub946_asset(original_business_use_percent=80, prior_section_179="5000.00",
                           prior_depreciation="7333.40")
        made = calculate_asset(row)
        self.assertEqual((made["business_cost"], made["macrs_basis"]), ("8000.00", "3000.00"))
        self.assertEqual(made["current_macrs"], "177.72")   # 14.81% x 3,000 x 40%
        self.assertEqual(made["section_179_recapture"]["line_35"], "814.80")


class PartialUseDisposal(unittest.TestCase):
    def test_default_business_percentage_allocation(self):
        made = calculate_asset(mixed_use_asset())
        d = made["disposition"]
        self.assertEqual((d["proceeds"], d["expense_of_sale"], d["cost_plus_expense"]),
                         ("4800.00", "300.00", "6300.00"))
        self.assertEqual((d["depreciation_allowed"], d["adjusted_basis"], d["gain_or_loss"]),
                         ("3696.00", "2604.00", "2196.00"))
        self.assertEqual((d["ordinary_recapture"], d["section_1231_gain"]), ("2196.00", "0.00"))
        self.assertEqual((d["total_proceeds"], d["total_expense_of_sale"]), ("8000.00", "500.00"))
        self.assertIn("personal-use part", d["review_note"])

    def test_reviewed_business_proceeds_and_expense_override_the_default(self):
        # Publication 544 requires allocating selling price and selling expenses; a reviewed
        # fair-market-value allocation can differ from the business-use percentage.
        made = calculate_asset(mixed_use_asset(business_proceeds="5000.00",
                                               business_expense_of_sale="300.00"))
        d = made["disposition"]
        self.assertEqual((d["proceeds"], d["expense_of_sale"], d["cost_plus_expense"]),
                         ("5000.00", "300.00", "6300.00"))
        self.assertEqual((d["gain_or_loss"], d["ordinary_recapture"]), ("2396.00", "2396.00"))

    def test_bad_or_unneeded_business_allocation_is_refused(self):
        with self.assertRaisesRegex(ValueError, "cannot be more than the total sales price"):
            calculate_asset(mixed_use_asset(business_proceeds="8000.01"))
        with self.assertRaisesRegex(ValueError, "cannot be more than the total expense of sale"):
            calculate_asset(mixed_use_asset(business_expense_of_sale="500.01"))
        with self.assertRaisesRegex(ValueError, "only to a disposal with less than 100%"):
            calculate_asset(mixed_use_asset(business_use_percent=100, prior_depreciation="10000.00",
                                            business_proceeds="8000.00"))
        with self.assertRaisesRegex(ValueError, "only with a disposal date"):
            calculate_asset(mixed_use_asset(disposed=None, proceeds=None, expense_of_sale=None,
                                            recapture_section=None, reviewed=None,
                                            business_proceeds="100.00"))

    def test_partial_use_business_loss_is_figured_but_not_routed(self):
        made = calculate_asset(mixed_use_asset(proceeds="1000.00", expense_of_sale="0.00"))
        d = made["disposition"]
        self.assertEqual((d["proceeds"], d["gain_or_loss"], d["routed"], d["reason"]),
                         ("600.00", "-1704.00", False, "loss"))
        self.assertIsNone(d["form_4797_line_13"])
        self.assertIsNone(d["form_4797_line_6"])
        self.assertEqual(made["form_4562_candidates"]["line_17"], "576.00")

    def test_partial_use_gain_is_limited_to_business_depreciation(self):
        made = calculate_asset(mixed_use_asset(proceeds="20000.00", expense_of_sale="0.00"))
        d = made["disposition"]
        self.assertEqual((d["proceeds"], d["gain_or_loss"]), ("12000.00", "9696.00"))
        self.assertEqual((d["ordinary_recapture"], d["section_1231_gain"]), ("3696.00", "6000.00"))
        self.assertEqual((d["form_4797_line_13"], d["form_4797_line_6"]), ("3696.00", "6000.00"))

    def test_partial_use_property_keeps_prior_depreciation_limit(self):
        with self.assertRaisesRegex(ValueError, "Prior depreciation cannot be more than the business cost"):
            calculate_asset(mixed_use_asset(prior_depreciation="6000.01"))


if __name__ == "__main__":
    unittest.main()
