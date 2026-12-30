"""PA fixed-asset state schedule tests built from the pinned 2025 PA-40 sources."""
import hashlib
import json
import unittest
from pathlib import Path

from taxora import state_fixed_assets
from taxora.fixed_asset_ledger import build_ledger

ROOT = Path(__file__).resolve().parents[1]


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


class PennsylvaniaSources(unittest.TestCase):
    def test_source_hashes_match_the_pinned_manifest(self):
        manifest = json.loads((ROOT / "data" / "pa-2025-sources-sha256.json").read_text(encoding="utf-8"))
        pin_by_file = {row["file"]: row for row in manifest["files"]}
        for name, digest in state_fixed_assets.SOURCES.items():
            with self.subTest(source=name):
                self.assertEqual(pin_by_file[name]["sha256"], digest)
                self.assertEqual(
                    hashlib.sha256((ROOT / "references" / "state-local" / "US-PA" / "2025" / name).read_bytes()).hexdigest(),
                    digest,
                )
                self.assertTrue(state_fixed_assets.OFFICIAL_URLS[name].startswith("https://www.pa.gov/"))

    def test_output_is_a_workpaper_not_a_return(self):
        made = build_ledger([asset()], state_schedules=("PA",))
        schedule = made["state_schedules"][0]
        self.assertEqual(schedule["status"], "workpaper")
        self.assertIs(schedule["not_a_return"], True)
        self.assertIn("not a PA return", " ".join(schedule["review_notes"]))
        self.assertIn("PA Schedule C-2", schedule["source"])


class PennsylvaniaSchedule(unittest.TestCase):
    def test_bonus_depreciation_is_disallowed_and_pa_uses_straight_line(self):
        # 10,000 cost; 1,000 section 179; 4,000 federal bonus; 5-year HY.
        # Federal basis 5,000; federal regular 1,000; federal total 1,000 + 4,000 + 1,000 = 6,000.
        # PA basis 10,000 - 1,000 = 9,000; PA straight-line 9,000 / 5 x 0.5 = 900.
        # PA total 1,000 + 900 = 1,900; add-back 6,000 - 1,900 = 4,100.
        made = build_ledger(
            [asset(section_179="1000.00", special_allowance="4000.00")],
            section_179_inputs={"total_cost": "10000.00", "business_income": "10000.00"},
            state_schedules=("PA",),
        )
        schedule = made["state_schedules"][0]
        row = schedule["rows"][0]
        self.assertEqual(row["federal_total_depreciation"], "6000.00")
        self.assertEqual(row["pa_basis"], "9000.00")
        self.assertEqual(row["pa_method"], "straight_line_half_year")
        self.assertEqual(row["pa_regular_depreciation"], "900.00")
        self.assertEqual(row["pa_total_deduction"], "1900.00")
        self.assertTrue(row["pa_basis_differs_from_federal"])
        self.assertEqual(row["pa_addback"], "4100.00")
        self.assertEqual(row["pa_subtraction"], "0.00")
        self.assertEqual(row["net_adjustment"], "4100.00")
        self.assertEqual(schedule["totals"], {
            "federal_total_depreciation": "6000.00", "pa_total_deduction": "1900.00",
            "pa_addback": "4100.00", "pa_subtraction": "0.00", "net_adjustment": "4100.00",
        })
        self.assertEqual(schedule["pa_schedule_c_candidates"]["line_13a_regular_depreciation"], "900.00")
        self.assertEqual(schedule["pa_schedule_c_candidates"]["line_13b_section_179"], "1000.00")

    def test_no_basis_difference_keeps_federal_depreciation(self):
        made = build_ledger([asset()], state_schedules=("PA",))
        row = made["state_schedules"][0]["rows"][0]
        self.assertEqual(row["federal_total_depreciation"], "2000.00")
        self.assertEqual(row["pa_total_deduction"], "2000.00")
        self.assertEqual(row["pa_method"], "same_as_federal")
        self.assertEqual(row["net_adjustment"], "0.00")
        self.assertFalse(row["pa_basis_differs_from_federal"])

    def test_mid_quarter_straight_line_uses_the_federal_convention(self):
        # 10,000 cost; 4,000 bonus; 5-year Q1. Federal basis 6,000 at 35% = 2,100;
        # federal total = 4,000 + 2,100 = 6,100. PA straight-line = 10,000 / 5 x 0.875 = 1,750.
        made = build_ledger([asset(convention="Q1", special_allowance="4000.00")], state_schedules=("PA",))
        row = made["state_schedules"][0]["rows"][0]
        self.assertEqual(row["federal_regular_depreciation"], "2100.00")
        self.assertEqual(row["federal_total_depreciation"], "6100.00")
        self.assertEqual(row["pa_method"], "straight_line_mid_quarter_q1")
        self.assertEqual(row["pa_regular_depreciation"], "1750.00")
        self.assertEqual(row["net_adjustment"], "4350.00")

    def test_real_property_without_bonus_matches_federal(self):
        made = build_ledger([{
            "description": "Synthetic building", "placed_in_service": "2025-03-08",
            "cost": "100000.00", "business_use_percent": 100,
            "property_kind": "nonresidential_real",
        }], state_schedules=("PA",))
        row = made["state_schedules"][0]["rows"][0]
        self.assertEqual(row["pa_method"], "same_as_federal")
        self.assertEqual(row["net_adjustment"], "0.00")
        self.assertEqual(row["federal_total_depreciation"], row["pa_total_deduction"])

    def test_business_use_uses_the_federal_business_cost(self):
        made = build_ledger([asset(business_use_percent=60, special_allowance="2400.00")], state_schedules=("PA",))
        row = made["state_schedules"][0]["rows"][0]
        self.assertEqual(row["federal_business_cost"], "6000.00")
        self.assertEqual(row["pa_basis"], "6000.00")
        # Federal basis 3,600 at 20% = 720; total 2,400 + 720 = 3,120.
        # PA straight-line 6,000 / 5 x 0.5 = 600; add-back 2,520.
        self.assertEqual(row["pa_regular_depreciation"], "600.00")
        self.assertEqual(row["net_adjustment"], "2520.00")


class PennsylvaniaRefusals(unittest.TestCase):
    def test_prior_year_asset_is_refused(self):
        with self.assertRaisesRegex(ValueError, "placed in service before 2025"):
            build_ledger([asset(placed_in_service="2024-03-01", prior_depreciation="2000.00")],
                         state_schedules=("PA",))

    def test_listed_property_is_refused(self):
        with self.assertRaisesRegex(ValueError, "listed property"):
            build_ledger([asset(listed_property={"passenger_automobile": False,
                                                 "qualified_business_pct": "100"})],
                         state_schedules=("PA",))

    def test_section_179_allowed_less_than_elected_is_refused(self):
        with self.assertRaisesRegex(ValueError, "section 179 allowed amount is less than"):
            build_ledger([asset(section_179="1000.00")],
                         section_179_inputs={"total_cost": "10000.00", "business_income": "0.00"},
                         state_schedules=("PA",))

    def test_other_state_is_refused(self):
        with self.assertRaisesRegex(ValueError, "covers only PA"):
            build_ledger([asset()], state_schedules=("NY",))

    def test_2026_pa_schedule_is_refused(self):
        with self.assertRaisesRegex(ValueError, "2026 PA state rules are not pinned"):
            build_ledger([asset(placed_in_service="2026-03-01")], tax_year=2026, state_schedules=("PA",))

    def test_duplicate_state_is_refused(self):
        with self.assertRaisesRegex(ValueError, "listed twice"):
            build_ledger([asset()], state_schedules=("PA", "pa"))


if __name__ == "__main__":
    unittest.main()
