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

    def test_review_schedule_record_includes_schedule_m3_ties(self):
        result = review_schedule_record({"schedule_m3": {
            "part1": {key: "0.00" for key in ("4", "5", "6", "7a", "7b", "7c", "8", "9", "10a")},
            "part2_line30a": "0.00", "part2_line30d": "0.00", "page1_line28": "0.00",
        }})
        self.assertEqual(result["schedule_m3"], {"part1_line11": "0.00", "part2_line30a": "0.00",
                                                  "part2_line30d": "0.00"})

    def test_review_schedule_record_calculates_schedule_m3_part2_summary(self):
        result = review_schedule_record({"schedule_m3": {
            "part1": {key: "0.00" for key in ("4", "5", "6", "7a", "7b", "7c", "8", "9", "10a")},
            "part2_summary": {
                "line26": {"a": "100.00", "b": "10.00", "c": "0.00", "d": "110.00"},
                "line27": {"a": "-100.00", "b": "-10.00", "c": "0.00", "d": "-110.00"},
                "line28": {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"},
            },
            "page1_line28": "0.00",
        }})
        self.assertEqual(result["schedule_m3"]["part2_line29a"]["d"], "0.00")
        self.assertEqual(result["schedule_m3"]["part2_line30"], result["schedule_m3"]["part2_line29a"])

    def test_review_schedule_record_computes_line26_from_part2_detail(self):
        zero_columns = {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"}
        result = review_schedule_record({"schedule_m3": {
            "part1": {key: "0.00" for key in ("4", "5", "6", "7a", "7b", "7c", "8", "9", "10a")},
            "part2_summary": {
                "lines1_25": {str(number): dict(zero_columns) for number in range(1, 26)},
                "line27": dict(zero_columns), "line28": dict(zero_columns),
            },
            "page1_line28": "0.00",
        }})
        self.assertEqual(result["schedule_m3"]["part2_line26"], zero_columns)

    def test_review_schedule_record_derives_part2_line27_from_part3_lines(self):
        zero_columns = {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"}
        result = review_schedule_record({"schedule_m3": {
            "part1": {key: "0.00" for key in ("4", "5", "6", "7a", "7b", "7c", "8", "9", "10a")},
            "part2_summary": {
                "lines1_25": {str(number): dict(zero_columns) for number in range(1, 26)},
                "part3_lines1_38": {str(number): dict(zero_columns) for number in range(1, 39)},
                "line28": dict(zero_columns),
            },
            "page1_line28": "0.00",
        }})
        self.assertEqual(result["schedule_m3"]["part3_line39"], zero_columns)
        self.assertEqual(result["schedule_m3"]["part2_line27"], zero_columns)
