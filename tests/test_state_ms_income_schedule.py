import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.state_ms_income_schedule import (
    FORM_SHA256, INSTRUCTIONS_SHA256, MississippiIncomeScheduleError,
    compute_83_122,
)
from taxora.state_ms_nonbusiness import LINES as NONBUSINESS_LINES
from taxora.state_ms_loss_schedule import FORM_SHA256 as LOSS_FORM_SHA256
from taxora.reference_files import reference_path


ROOT = reference_path("state-local", "US-MS", "2025")
FORM = "83122258.pdf"
INSTRUCTIONS = "2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf"
APPORTIONMENT = dict(property_begin_ms="0", property_end_ms="500", annual_rent_ms="0",
                     property_begin_everywhere="0", property_end_everywhere="1000",
                     annual_rent_everywhere="0", payroll_ms="500", payroll_everywhere="1000",
                     sales_ms="625", sales_everywhere="1000", method="retail_wholesale")


def nonbusiness_inputs(everywhere_income="0", ms_income="0"):
    rows = [{"line": line, "everywhere_income_loss": "0", "mississippi_income_loss": "0",
             "everywhere_related_expenses": "0", "mississippi_related_expenses": "0"}
            for line in NONBUSINESS_LINES]
    rows[0]["everywhere_income_loss"] = everywhere_income
    rows[0]["mississippi_income_loss"] = ms_income
    return {"rows": rows}

BASE = {
    "federal_taxable_income": "100000.00",
    "state_local_foreign_income_taxes": "5000",
    "other_state_municipal_interest_net": "1000",
    "excess_depletion": "0",
    "federal_capital_loss_carryover": "0",
    "federal_special_depreciation": "10000",
    "other_additions": "250",
    "us_obligation_interest_net": "1500",
    "wages_reduced_for_federal_credits": "2000",
    "flow_through_income_loss": "3000",
    "construction_mineral_income_loss": "0",
    "additional_state_depreciation": "4000",
    "other_deductions": "500",
    "ms_flow_through_income_loss": "1200",
    "ms_construction_mineral_income_loss": "0",
    "credit_related_adjustment": "0",
    "other_ms_adjustments": "0",
    "income_exemption": "1000",
}
LOSS = {"nol_vintages": [{"loss_year": 2024, "remaining_balance": "2000"}],
        "capital_loss_vintages": [{"loss_year": 2024, "remaining_balance": "500"}],
        "mississippi_capital_gains_available": "500"}


class Mississippi8322Tests(unittest.TestCase):
    def test_federal_additions_deductions_and_100_percent_mississippi_path(self):
        result = compute_83_122(is_100_percent_mississippi=True, loss_schedule_inputs=LOSS, **BASE)
        lines = result["lines"]
        self.assertEqual(lines["8"], Decimal("16250"))
        self.assertEqual(lines["15"], Decimal("11000"))
        self.assertEqual(lines["16"], Decimal("105250"))
        self.assertEqual(lines["20"], Decimal("105250"))
        self.assertNotIn("17", lines)
        self.assertEqual(lines["27"], Decimal("106950"))
        self.assertEqual(lines["30"], Decimal("103950"))
        self.assertEqual(result["supporting_schedules"]["83-155"]["source_hashes"]["form_83_155_2025"], LOSS_FORM_SHA256)

    def test_multistate_nonbusiness_and_apportionment(self):
        result = compute_83_122(is_100_percent_mississippi=False,
                                apportionment_schedule_inputs=APPORTIONMENT,
                                nonbusiness_schedule_inputs=nonbusiness_inputs("8000", "1000"),
                                loss_schedule_inputs=LOSS, **BASE)
        lines = result["lines"]
        self.assertEqual(lines["18"], Decimal("97250"))
        self.assertEqual(lines["20"], Decimal("60781"))
        self.assertEqual(lines["27"], Decimal("63481"))
        self.assertEqual(lines["30"], Decimal("60481"))

    def test_negative_nonbusiness_loss_is_added_back_to_business_income(self):
        result = compute_83_122(is_100_percent_mississippi=False,
                                apportionment_schedule_inputs=dict(APPORTIONMENT, sales_ms="500"),
                                nonbusiness_schedule_inputs=nonbusiness_inputs("-2000", "0"),
                                loss_schedule_inputs=LOSS, **BASE)
        self.assertEqual(result["lines"]["18"], Decimal("107250"))
        self.assertEqual(result["lines"]["20"], Decimal("53625"))

    def test_all_printed_adjustment_fields_are_required(self):
        values = dict(BASE)
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "requires reviewed Form 83-155"):
            compute_83_122(is_100_percent_mississippi=True, **values)
        del values["other_ms_adjustments"]
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "Missing Form 83-122"):
            compute_83_122(is_100_percent_mississippi=True, loss_schedule_inputs=LOSS, **values)

    def test_multistate_requires_reviewed_83_125_and_83_150_schedules(self):
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "requires reviewed Form 83-150"):
            compute_83_122(is_100_percent_mississippi=False, loss_schedule_inputs=LOSS, **BASE)
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "requires reviewed Form 83-125"):
            compute_83_122(is_100_percent_mississippi=False,
                           nonbusiness_schedule_inputs=nonbusiness_inputs(), loss_schedule_inputs=LOSS, **BASE)
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "opaque ratio"):
            compute_83_122(is_100_percent_mississippi=False, apportionment_ratio="0.5",
                           nonbusiness_schedule_inputs=nonbusiness_inputs(), loss_schedule_inputs=LOSS, **BASE)

    def test_unknown_and_100_percent_incompatible_inputs_refused(self):
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "Unknown"):
            compute_83_122(is_100_percent_mississippi=True, **dict(BASE, misspelled="1"))
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "Do not provide"):
            compute_83_122(is_100_percent_mississippi=True, apportionment_ratio="1", **BASE)
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "Do not provide Form 83-150"):
            compute_83_122(is_100_percent_mississippi=True,
                           nonbusiness_schedule_inputs=nonbusiness_inputs(), **BASE)

    def test_nol_schedule_limits_deduction_to_income_and_preserves_balance(self):
        result = compute_83_122(is_100_percent_mississippi=True, loss_schedule_inputs=dict(
            LOSS, nol_vintages=[{"loss_year": 2024, "remaining_balance": "999999"}]), **BASE)
        schedule = result["supporting_schedules"]["83-155"]["part_i"]
        self.assertEqual(result["lines"]["28"], result["lines"]["27"])
        self.assertEqual(schedule["line2_nol_used_current_year"], result["lines"]["28"])
        self.assertEqual(schedule["line3_nol_remaining_carryforward"], Decimal("999999") - result["lines"]["28"])

    def test_form_and_instructions_match_pinned_reference_pdfs(self):
        if not ROOT.exists():
            self.skipTest("Mississippi 2025 reference directory unavailable")
        self.assertEqual(hashlib.sha256((ROOT / FORM).read_bytes()).hexdigest(), FORM_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / INSTRUCTIONS).read_bytes()).hexdigest(), INSTRUCTIONS_SHA256)


if __name__ == "__main__":
    unittest.main()
