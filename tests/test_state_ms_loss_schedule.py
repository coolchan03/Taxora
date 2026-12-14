import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.state_ms_loss_schedule import (
    FORM_SHA256, INSTRUCTIONS_SHA256, MississippiLossScheduleError, compute_83_155,
)
from taxora.reference_files import reference_path


ROOT = reference_path("state-local", "US-MS", "2025")
FORM = "83155258.pdf"
INSTRUCTIONS = "2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf"


class Mississippi83155Tests(unittest.TestCase):
    def test_oldest_eligible_losses_apply_with_caps_and_balances(self):
        result = compute_83_155(
            tax_year=2025,
            nol_vintages=[{"loss_year": 2023, "remaining_balance": "3000"},
                          {"loss_year": 2010, "remaining_balance": "8000"}],
            capital_loss_vintages=[{"loss_year": 2022, "remaining_balance": "7000"},
                                   {"loss_year": 2024, "remaining_balance": "5000"}],
            mississippi_taxable_income_before_nol="6000",
            mississippi_capital_gains_available="2500",
        )
        self.assertEqual(result["part_i"]["line1_available_nol"], Decimal("11000"))
        self.assertEqual(result["part_i"]["line2_nol_used_current_year"], Decimal("6000"))
        self.assertEqual(result["part_i"]["line3_nol_remaining_carryforward"], Decimal("5000"))
        self.assertEqual(result["part_i"]["vintages"][0]["loss_year"], 2010)
        self.assertEqual(result["part_i"]["vintages"][0]["ending_balance"], Decimal("2000"))
        self.assertEqual(result["part_ii"]["line2_capital_loss_used_current_year"], Decimal("2500"))
        self.assertEqual(result["part_ii"]["line3_capital_loss_remaining_carryforward"], Decimal("9500"))

    def test_expired_vintages_excluded_and_reported(self):
        result = compute_83_155(
            tax_year=2025,
            nol_vintages=[{"loss_year": 2004, "remaining_balance": "100"},
                          {"loss_year": 2005, "remaining_balance": "200"}],
            capital_loss_vintages=[{"loss_year": 2019, "remaining_balance": "300"},
                                   {"loss_year": 2020, "remaining_balance": "400"}],
            mississippi_taxable_income_before_nol="1000",
            mississippi_capital_gains_available="1000",
        )
        self.assertEqual(result["part_i"]["line2_nol_used_current_year"], Decimal("200"))
        self.assertEqual(result["part_i"]["expired_balance"], Decimal("100"))
        self.assertEqual(result["part_ii"]["line2_capital_loss_used_current_year"], Decimal("400"))
        self.assertEqual(result["part_ii"]["expired_balance"], Decimal("300"))

    def test_current_year_loss_duplicate_year_and_negative_balance_rejected(self):
        base = dict(tax_year=2025, nol_vintages=[], capital_loss_vintages=[],
                    mississippi_taxable_income_before_nol="0", mississippi_capital_gains_available="0")
        with self.assertRaisesRegex(MississippiLossScheduleError, "current-year"):
            compute_83_155(**dict(base, nol_vintages=[{"loss_year": 2025, "remaining_balance": "5"}]))
        with self.assertRaisesRegex(MississippiLossScheduleError, "Duplicate"):
            compute_83_155(**dict(base, nol_vintages=[{"loss_year": 2024, "remaining_balance": "5"},
                                                       {"loss_year": 2024, "remaining_balance": "5"}]))
        with self.assertRaisesRegex(MississippiLossScheduleError, "nonnegative"):
            compute_83_155(**dict(base, capital_loss_vintages=[{"loss_year": 2024, "remaining_balance": "-1"}]))

    def test_pdf_sources_match_pinned_references(self):
        if not ROOT.exists():
            self.skipTest("Mississippi 2025 reference directory unavailable")
        self.assertEqual(hashlib.sha256((ROOT / FORM).read_bytes()).hexdigest(), FORM_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / INSTRUCTIONS).read_bytes()).hexdigest(), INSTRUCTIONS_SHA256)


if __name__ == "__main__":
    unittest.main()
