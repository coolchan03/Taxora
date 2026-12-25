"""Calculate adapters for 2025 Schedule 1-A, Schedule H, Schedule J and Form 1120 Schedule N."""
import json
import unittest

from taxora import form_calcs
from taxora.diagnostics import DiagnosticError
from taxora.print_from_calc import entry_values


class Schedule1AAdapterTests(unittest.TestCase):
    def test_screen_values_and_questions_reach_the_screen(self):
        screen = {"1040s1a:p1:1": "50000", "1040s1a:p1:2a": "1000", "1040s1a:p1:2b": "2000",
                  "1040s1a:p1:2c": "1000", "1040s1a:p1:2d": "1000", "1040s1a:p1:4a": "3000"}
        answers = {"filing_status": "single", "senior_self_eligible": "no",
                   "senior_spouse_eligible": "no"}
        result, page = form_calcs.run("1040s1a", screen, answers, reviewed=True)
        self.assertIsNone(page)
        self.assertEqual((result["2e"], result["3"], result["13"]), ("5000.00", "55000.00", "3000.00"))
        values, _ = entry_values("1040s1a", result)
        self.assertEqual(values["1040s1a:p1:3"], "55000.00")
        self.assertEqual(values["1040s1a:p1:13"], "3000.00")

    def test_missing_filing_status_is_refused(self):
        with self.assertRaises(DiagnosticError):
            form_calcs.run("1040s1a", {"1040s1a:p1:1": "50000"}, {}, reviewed=True)


class ScheduleHAdapterTests(unittest.TestCase):
    def test_section_a_from_screen_and_questions(self):
        screen = {"1040sh:p1:1": "10000", "1040sh:p1:3": "10000", "1040sh:p1:5": "0",
                  "1040sh:p1:7": "0", "1040sh:p2:14": "100", "1040sh:p2:15": "7000"}
        answers = {"line_a": "yes", "line9": "yes", "line10": "yes", "line11": "yes",
                   "line12": "yes", "line27_required_1040": "yes", "section_a_state": "CA",
                   "state_rows": "", "late_contributions": "", "credit_reduction_rows": ""}
        result, page = form_calcs.run("1040sh", screen, answers, reviewed=True)
        self.assertIsNone(page)
        self.assertEqual(result["section"], "A")
        self.assertEqual(result["lines"]["16"], "42.00")
        self.assertEqual(result["lines"]["26"], "1572.00")
        values, _ = entry_values("1040sh", result)
        self.assertEqual(values["1040sh:p2:16"], "42.00")
        self.assertEqual(values["1040sh:p2:26"], "1572.00")

    def test_line_c_yes_skips_line9(self):
        screen = {"1040sh:p2:15": "7000", "1040sh:p2:14": "0"}
        answers = {"line_a": "no", "line_b": "no", "line_c": "yes", "line9": "no",
                   "line10": "yes", "line11": "yes", "line12": "yes",
                   "line27_required_1040": "yes", "section_a_state": "TX"}
        result, _ = form_calcs.run("1040sh", screen, answers, reviewed=True)
        self.assertEqual(result["section"], "A")
        self.assertEqual(result["lines"]["26"], "42.00")
        self.assertEqual(result["lines"]["1"], "0.00")

    def test_section_b_state_rows_json(self):
        screen = {"1040sh:p1:1": "4000", "1040sh:p1:3": "4000", "1040sh:p1:5": "0",
                  "1040sh:p1:7": "0", "1040sh:p2:20": "10000"}
        answers = {"line_a": "yes", "line9": "yes", "line10": "no", "line11": "yes",
                   "line12": "yes", "line27_required_1040": "yes",
                   "state_rows": json.dumps([
                       {"state": "CA", "wages": "7000", "rate": "0.015", "contributions": "105"},
                       {"state": "TX", "wages": "3000", "rate": "0.054", "contributions": "162"}])}
        result, _ = form_calcs.run("1040sh", screen, answers, reviewed=True)
        self.assertEqual(result["section"], "B")
        self.assertEqual(result["lines"]["24"], "60.00")
        self.assertEqual(result["lines"]["26"], "672.00")
        values, _ = entry_values("1040sh", result)
        self.assertEqual(values["1040sh:p2:24"], "60.00")
        self.assertEqual(values["1040sh:p2:26"], "672.00")

    def test_bad_state_rows_json_is_refused(self):
        screen = {"1040sh:p1:1": "4000", "1040sh:p1:3": "4000", "1040sh:p2:20": "10000"}
        answers = {"line_a": "yes", "line9": "yes", "line10": "no", "line11": "yes",
                   "line12": "yes", "line27_required_1040": "yes", "state_rows": "{bad"}
        with self.assertRaises(DiagnosticError):
            form_calcs.run("1040sh", screen, answers, reviewed=True)


class ScheduleJAdapterTests(unittest.TestCase):
    def test_screen_values_map_to_lines(self):
        screen = {"1040sj:p1:1": "300000", "1040sj:p1:2a": "90000", "1040sj:p1:5": "20000",
                  "1040sj:p1:9": "10000", "1040sj:p1:13": "5000", "1040sj:p1:19": "1000",
                  "1040sj:p1:20": "500", "1040sj:p1:21": "200"}
        result, page = form_calcs.run("1040sj", screen, {"filing_status": "single"}, reviewed=True)
        self.assertIsNone(page)
        self.assertEqual(result["line23"], "57728.00")
        values, _ = entry_values("1040sj", result)
        self.assertEqual(values["1040sj:p2:23"], "57728.00")
        self.assertEqual(values["1040sj:p1:3"], "210000.00")


class ScheduleNAdapterTests(unittest.TestCase):
    def test_counts_and_country_reach_schedule_n(self):
        screen = {"1120sn:p1:7c": "0", "1120sn:p1:w3": "2", "1120sn:p1:w4": "1",
                  "1120sn:p1:w5": "0", "1120sn:p1:w6": "0", "1120sn:p1:w7": "0",
                  "1120sn:p1:w8": "", "1120sn:p1:w9": "0"}
        answers = {"line_1a": "yes", "line_3": "no", "line_5": "no", "line_6a": "no",
                   "line_7a": "no", "line_8": "no"}
        result, page = form_calcs.run("1120sn", screen, answers, reviewed=True)
        self.assertIsNone(page)
        self.assertEqual(result, {"7c": "0.00"})
        values, _ = entry_values("1120sn", result)
        self.assertEqual(values["1120sn:p1:7c"], "0.00")

    def test_country_and_line_7c(self):
        screen = {"1120sn:p1:7c": "1250.50", "1120sn:p1:w8": "Canada", "1120sn:p1:w9": "1"}
        answers = {"line_1a": "no", "line_3": "no", "line_5": "no", "line_6a": "yes",
                   "line_7a": "yes", "line_8": "no"}
        result, _ = form_calcs.run("1120sn", screen, answers, reviewed=True)
        self.assertEqual(result["7c"], "1250.50")
        values, _ = entry_values("1120sn", result)
        self.assertEqual(values["1120sn:p1:7c"], "1250.50")

    def test_missing_question_is_refused(self):
        screen = {"1120sn:p1:7c": "0"}
        with self.assertRaises(DiagnosticError):
            form_calcs.run("1120sn", screen, {"line_1a": "no"}, reviewed=True)


if __name__ == "__main__":
    unittest.main()
