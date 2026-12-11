import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.state_ms_income_schedule import (
    FORM_SHA256, INSTRUCTIONS_SHA256, MississippiIncomeScheduleError,
    compute_83_122,
)
from taxora.state_ms_nonbusiness import LINES as NONBUSINESS_LINES


ROOT = Path(r"D:\AI Projects\Taxora\references\state-local\US-MS\2025")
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
    "ms_capital_loss_deduction": "500",
    "other_ms_adjustments": "0",
    "ms_nol_deduction": "2000",
    "income_exemption": "1000",
}


class Mississippi8322Tests(unittest.TestCase):
    def test_federal_additions_deductions_and_100_percent_mississippi_path(self):
        result = compute_83_122(is_100_percent_mississippi=True, **BASE)
        lines = result["lines"]
        self.assertEqual(lines["8"], Decimal("16250"))
        self.assertEqual(lines["15"], Decimal("11000"))
        self.assertEqual(lines["16"], Decimal("105250"))
        self.assertEqual(lines["20"], Decimal("105250"))
        self.assertNotIn("17", lines)
        self.assertEqual(lines["27"], Decimal("106950"))
        self.assertEqual(lines["30"], Decimal("103950"))

    def test_multistate_nonbusiness_and_apportionment(self):
        result = compute_83_122(is_100_percent_mississippi=False,
                                apportionment_schedule_inputs=APPORTIONMENT,
                                nonbusiness_schedule_inputs=nonbusiness_inputs("8000", "1000"), **BASE)
        lines = result["lines"]
        self.assertEqual(lines["18"], Decimal("97250"))
        self.assertEqual(lines["20"], Decimal("60781"))
        self.assertEqual(lines["27"], Decimal("63481"))
        self.assertEqual(lines["30"], Decimal("60481"))

    def test_negative_nonbusiness_loss_is_added_back_to_business_income(self):
        result = compute_83_122(is_100_percent_mississippi=False,
                                apportionment_schedule_inputs=dict(APPORTIONMENT, sales_ms="500"),
                                nonbusiness_schedule_inputs=nonbusiness_inputs("-2000", "0"),
                                **BASE)
        self.assertEqual(result["lines"]["18"], Decimal("107250"))
        self.assertEqual(result["lines"]["20"], Decimal("53625"))

    def test_all_printed_adjustment_fields_are_required(self):
        values = dict(BASE)
        del values["ms_capital_loss_deduction"]
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "Missing Form 83-122"):
            compute_83_122(is_100_percent_mississippi=True, **values)

    def test_multistate_requires_reviewed_83_125_and_83_150_schedules(self):
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "requires reviewed Form 83-150"):
            compute_83_122(is_100_percent_mississippi=False, **BASE)
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "requires reviewed Form 83-125"):
            compute_83_122(is_100_percent_mississippi=False,
                           nonbusiness_schedule_inputs=nonbusiness_inputs(), **BASE)
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "opaque ratio"):
            compute_83_122(is_100_percent_mississippi=False, apportionment_ratio="0.5",
                           nonbusiness_schedule_inputs=nonbusiness_inputs(), **BASE)

    def test_unknown_and_100_percent_incompatible_inputs_refused(self):
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "Unknown"):
            compute_83_122(is_100_percent_mississippi=True, **dict(BASE, misspelled="1"))
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "Do not provide"):
            compute_83_122(is_100_percent_mississippi=True, apportionment_ratio="1", **BASE)
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "Do not provide Form 83-150"):
            compute_83_122(is_100_percent_mississippi=True,
                           nonbusiness_schedule_inputs=nonbusiness_inputs(), **BASE)

    def test_nol_cannot_exceed_positive_mississippi_income(self):
        with self.assertRaisesRegex(MississippiIncomeScheduleError, "line 28 NOL"):
            compute_83_122(is_100_percent_mississippi=True,
                           **dict(BASE, ms_nol_deduction="999999"))

    def test_form_and_instructions_match_pinned_reference_pdfs(self):
        if not ROOT.exists():
            self.skipTest("Mississippi 2025 reference directory unavailable")
        self.assertEqual(hashlib.sha256((ROOT / FORM).read_bytes()).hexdigest(), FORM_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / INSTRUCTIONS).read_bytes()).hexdigest(), INSTRUCTIONS_SHA256)


if __name__ == "__main__":
    unittest.main()
