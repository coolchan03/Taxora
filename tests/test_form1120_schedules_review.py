import unittest

from taxora.form1120_schedules_review import review_schedule_record
from taxora.diagnostics import DiagnosticError


class Form1120ScheduleReviewTests(unittest.TestCase):
    def test_review_schedule_record_returns_json_safe_outputs(self):
        result = review_schedule_record({
            "schedule_l": {"assets": {"cash": "100.00"},
                           "liabilities": {"ap": "40.00"}, "equity": {"capital": "60.00"}},
            "schedule_m1": {key: "0.00" for key in (
                "net_income_per_books", "federal_income_tax_per_books", "excess_capital_losses",
                "income_not_recorded_on_books", "expenses_not_deducted",
                "income_on_books_not_on_return", "deductions_not_charged_to_books")},
            "schedule_m2": {key: "0.00" for key in (
                "beginning", "net_income_per_books", "other_increases", "cash_distributions",
                "stock_distributions", "property_distributions", "other_decreases")},
        })
        self.assertTrue(result["schedule_l"]["balanced"])
        self.assertEqual(result["schedule_m1"]["10"], "0.00")
        self.assertEqual(result["schedule_m2"]["8"], "0.00")

    def test_unknown_schedule_section_is_refused(self):
        with self.assertRaises(DiagnosticError):
            review_schedule_record({"schedule_unknown": {}})
