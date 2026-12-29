"""Fixed-asset ledger remaining-gap tests (2025): disposed section 179 property, listed-property disposal guidance and state schedules."""
import unittest

from taxora import fixed_asset_ledger
from taxora.fixed_asset_ledger import build_ledger, calculate_asset


def section_179_disposed(**changes):
    """Publication 946 (2025) chapter 2 example asset, sold in 2025 with full business use."""
    row = {
        "description": "Section 179 equipment",
        "placed_in_service": "2023-01-15",
        "cost": "10000.00",
        "business_use_percent": 100,
        "recovery_years": 3,
        "convention": "HY",
        "prior_section_179": "5000.00",
        "prior_depreciation": "8889.00",
        "disposed": "2025-05-15",
        "proceeds": "7000.00",
        "expense_of_sale": "0.00",
        "recapture_section": "1245",
        "reviewed": True,
    }
    row.update(changes)
    return row


class DisposedSection179(unittest.TestCase):
    def test_disposal_uses_part_iii_recapture_and_keeps_part_iv_empty(self):
        made = calculate_asset(section_179_disposed())
        # 3-year HY year 3 is 14.81% of the 5,000 basis, half-year disposal fraction: 370.25.
        self.assertEqual(made["current_macrs"], "370.25")
        d = made["disposition"]
        self.assertEqual((d["depreciation_allowed"], d["adjusted_basis"], d["gain_or_loss"]),
                         ("9259.25", "740.75", "6259.25"))
        self.assertEqual(d["section_179_recapture"]["recaptured_from_section_179"], "5000.00")
        self.assertIn("recaptured in Part III, not Part IV", d["review_note"])
        ledger = build_ledger([section_179_disposed()])
        self.assertEqual(ledger["form_4797"], {"line_6": "0.00", "line_13": "6259.25"})
        self.assertEqual(ledger["form_4797_part_iv"], [])
        self.assertEqual(ledger["totals"]["section_179_recapture"], "0.00")
        self.assertEqual(ledger["not_built"], ["state schedules"])

    def test_disposal_loss_shows_no_section_179_recapture_amount(self):
        made = calculate_asset(section_179_disposed(proceeds="500.00"))
        d = made["disposition"]
        self.assertEqual((d["gain_or_loss"], d["routed"]), ("-240.75", False))
        self.assertEqual(d["section_179_recapture"]["ordinary_recapture"], "0.00")
        self.assertEqual(d["section_179_recapture"]["recaptured_from_section_179"], "0.00")
        self.assertIsNone(d["form_4797_line_13"])

    def test_disposed_section_179_needs_the_same_business_use_percentage(self):
        with self.assertRaisesRegex(ValueError, "same business-use percentage"):
            calculate_asset(section_179_disposed(business_use_percent=40))

    def test_disposed_section_179_still_needs_prior_depreciation_to_include_it(self):
        with self.assertRaisesRegex(ValueError, "must include the prior section 179"):
            calculate_asset(section_179_disposed(prior_depreciation="4000.00"))


class ListedPropertyDisposalGuidance(unittest.TestCase):
    def test_listed_property_disposal_names_the_unpinned_publication(self):
        row = {
            "description": "Sedan",
            "placed_in_service": "2023-02-15",
            "cost": "40000.00",
            "business_use_percent": 100,
            "recovery_years": 5,
            "convention": "HY",
            "prior_depreciation": "5200.00",
            "disposed": "2025-05-15",
            "proceeds": "20000.00",
            "recapture_section": "1245",
            "reviewed": True,
            "listed_property": {"passenger_automobile": True, "qualified_business_pct": "100"},
        }
        with self.assertRaisesRegex(ValueError, "listed-property disposal") as caught:
            calculate_asset(row)
        text = str(caught.exception)
        self.assertIn("Publication 463", text)
        self.assertIn("Form 4562 Part V and Form 4797 Part III", text)


class StateSchedulesStillOpen(unittest.TestCase):
    def test_state_schedules_are_still_reported_as_not_built(self):
        made = build_ledger([{
            "description": "Equipment",
            "placed_in_service": "2025-03-01",
            "cost": "10000.00",
            "business_use_percent": 100,
            "recovery_years": 5,
            "convention": "HY",
        }])
        self.assertIn("state schedules", made["not_built"])
        self.assertIn("state depreciation add-back rule is pinned", fixed_asset_ledger.__doc__ or "")


if __name__ == "__main__":
    unittest.main()
