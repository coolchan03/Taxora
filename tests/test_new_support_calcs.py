"""Calculate adapters for 2025 Schedule 1-A, Schedule H, Schedule J, Form 1120 Schedule N,
Form 1040-SR, Form 8889, Form 8993, Form 7203 and Form 8611."""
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


class Form1040SRAdapterTests(unittest.TestCase):
    def test_screen_lines_across_pages_figure_the_totals(self):
        screen = {"1040s:p1:1z": "50000", "1040s:p2:2b": "1000", "1040s:p2:3b": "2000",
                  "1040s:p2:4b": "3000", "1040s:p2:5b": "4000", "1040s:p2:6b": "5000",
                  "1040s:p2:10": "2000", "1040s:p2:12e": "15000", "1040s:p2:16": "1000",
                  "1040s:p2:19": "200", "1040s:p3:25d": "1000", "1040s:p3:26": "500",
                  "1040s:p3:27a": "100"}
        result, page = form_calcs.run("1040s", screen, {}, reviewed=True)
        self.assertIsNone(page)
        self.assertEqual((result["9"], result["11a"], result["15"], result["18"], result["22"],
                          result["24"], result["32"], result["33"], result["34"], result["37"]),
                         ("65000.00", "63000.00", "48000.00", "1000.00", "800.00",
                          "800.00", "100.00", "1600.00", "800.00", "0.00"))
        values, unmapped = entry_values("1040s", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(values["1040s:p2:9"], "65000.00")
        self.assertEqual(values["1040s:p2:24"], "800.00")
        self.assertEqual(values["1040s:p3:34"], "800.00")

    def test_blank_screen_lines_count_as_zero(self):
        result, _ = form_calcs.run("1040s", {}, {}, reviewed=True)
        self.assertEqual((result["9"], result["15"], result["34"]), ("0.00", "0.00", "0.00"))


class Form8889AdapterTests(unittest.TestCase):
    def test_full_year_self_coverage_and_deduction(self):
        screen = {"8889:p1:2": "4300", "8889:p1:4": "0"}
        answers = {"months": ",".join(["self"] * 12), "age_55_or_older": "no", "married": "no",
                   "dependent": "no", "spouse_separate_hsa_family": "no"}
        result, page = form_calcs.run("8889", screen, answers, reviewed=True)
        self.assertEqual(page, 1)
        self.assertEqual((result["lines"]["3"], result["lines"]["8"], result["lines"]["13"]),
                         ("4300.00", "4300.00", "4300.00"))
        values, unmapped = entry_values("8889", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(values["8889:p1:13"], "4300.00")

    def test_family_coverage_and_excepted_distribution(self):
        screen = {"8889:p1:2": "9000", "8889:p1:4": "0", "8889:p1:14a": "2000",
                  "8889:p1:14b": "0", "8889:p1:15": "500"}
        answers = {"months": ",".join(["family"] * 12), "age_55_or_older": "no", "married": "no",
                   "dependent": "no", "spouse_separate_hsa_family": "no",
                   "excepted_distributions": "100"}
        result, _ = form_calcs.run("8889", screen, answers, reviewed=True)
        self.assertEqual((result["lines"]["3"], result["lines"]["13"], result["lines"]["16"],
                          result["lines"]["17b"]),
                         ("8550.00", "8550.00", "1500.00", "280.00"))
        values, _ = entry_values("8889", result)
        self.assertEqual(values["8889:p1:17b"], "280.00")

    def test_bad_month_list_is_refused(self):
        with self.assertRaises(ValueError):
            form_calcs.run("8889", {"8889:p1:2": "4300"},
                           {"months": "self,self", "age_55_or_older": "no", "married": "no",
                            "dependent": "no", "spouse_separate_hsa_family": "no"}, reviewed=True)


class Form8993AdapterTests(unittest.TestCase):
    def screen(self):
        return {"8993:p1:1": "1000000", "8993:p1:2a": "100000", "8993:p1:5": "100000",
                "8993:p1:9a.A": "400000", "8993:p1:9a.B": "100000", "8993:p1:9a.C": "100000",
                "8993:p1:10a.A": "200000", "8993:p1:12.A": "40000", "8993:p1:14": "30000",
                "8993:p1:15": "10000", "8993:p1:16": "20000", "8993:p1:22": "100000",
                "8993:p1:24": "500000"}

    def answers(self):
        return {"qbai": "2000000", "partnership_qbai": "0", "section78_gilti_grossup": "10000"}

    def test_columns_and_reviewed_qbai_reach_the_screen(self):
        result, page = form_calcs.run("8993", self.screen(), self.answers(), reviewed=True)
        self.assertEqual(page, 1)
        self.assertEqual((result["lines"]["28"], result["lines"]["29"], result["lines"]["20"],
                          result["lines"]["9c.A"]),
                         ("84375.00", "55000.00", "0.375000", "400000.00"))
        values, unmapped = entry_values("8993", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(values["8993:p1:28"], "84375.00")
        self.assertEqual(values["8993:p1:20"], "0.375000")
        self.assertEqual(values["8993:p1:9c.A"], "400000.00")

    def test_inconsistent_source_allocation_is_refused(self):
        screen = self.screen()
        screen["8993:p1:10a.A"] = "500000"
        with self.assertRaises(DiagnosticError):
            form_calcs.run("8993", screen, self.answers(), reviewed=True)


class Form7203AdapterTests(unittest.TestCase):
    def screen(self):
        return {"7203:p1:1": "3000", "7203:p1:2": "100", "7203:p1:3j": "50",
                "7203:p1:3l": "20", "7203:p1:3m": "30", "7203:p1:8b": "10",
                "7203:p1:8c": "20", "7203:p1:13": "40"}

    def answers(self):
        return {"k1": json.dumps({"1": "5000", "2": "1000",
                                  "16": {"A": "200", "C": "100", "D": "300", "F": "50"}}),
                "loans": json.dumps([{"loan_id": "L1", "kind": "formal", "16": "2000",
                                      "17": "0", "19": "500", "21": "1200"}]),
                "carryover": json.dumps({"35": "100"})}

    def test_screen_k1_loan_and_carryover_reach_the_screen(self):
        result, page = form_calcs.run("7203", self.screen(), self.answers(), reviewed=True)
        self.assertIsNone(page)
        self.assertEqual((result["lines"]["15"], result["lines"]["16.a"],
                          result["lines"]["16.d"], result["lines"]["47.c"]),
                         ("7980.00", "2000.00", "2000.00", "150.00"))
        values, unmapped = entry_values("7203", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(values["7203:p1:15"], "7980.00")
        self.assertEqual(values["7203:p1:16.a"], "2000.00")
        self.assertEqual(values["7203:p2:47.c"], "150.00")
        self.assertNotIn("7203:p2:25.a", values)

    def test_more_than_three_loans_and_bad_json_are_refused(self):
        loan = {"loan_id": "L", "kind": "formal", "16": "100", "17": "0", "19": "0", "21": "0"}
        answers = self.answers()
        answers["loans"] = json.dumps([dict(loan, loan_id=f"L{n}") for n in range(4)])
        with self.assertRaises(DiagnosticError):
            form_calcs.run("7203", self.screen(), answers, reviewed=True)
        answers = self.answers()
        answers["k1"] = "{bad"
        with self.assertRaises(DiagnosticError):
            form_calcs.run("7203", self.screen(), answers, reviewed=True)


class Form8611AdapterTests(unittest.TestCase):
    def screen(self):
        return {"8611:p1:1": "100000", "8611:p1:2": "10000", "8611:p1:11": "0",
                "8611:p1:w3": "1 Main St", "8611:p1:w4": "123456789", "8611:p1:w5": "2016-01-01"}

    def answers(self):
        return {"building_id": "B1", "recapture_year": "8", "recapture_tax_year": "2025",
                "prior_qualified_basis": "1000000", "current_qualified_basis": "800000",
                "post_first_year_additions": "0", "taxable_disposition": "yes",
                "set_aside_breached": "no", "tax_exempt_bond": "no", "prior_recapture": "0",
                "unused_credits": "0", "unused_basis_addition_credits": "0", "interest_vintages": ""}

    def test_building_workpaper_answers_reach_the_screen(self):
        result, page = form_calcs.run("8611", self.screen(), self.answers(), reviewed=True)
        self.assertEqual(page, 1)
        lines = result["lines"]
        self.assertEqual((lines["1"], lines["2"], lines["3"], lines["5"], lines["7"],
                          lines["10"], lines["12"], lines["14"]),
                         ("100000.00", "10000.00", "90000.00", "29970.00", "29970.00",
                          "29970.00", "29970.00", "29970.00"))
        for manual in ("4", "6", "8", "16", "17"):
            self.assertNotIn(manual, lines)
        values, unmapped = entry_values("8611", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(values["8611:p1:5"], "29970.00")
        self.assertEqual(values["8611:p1:14"], "29970.00")

    def test_missing_reviewed_answer_is_refused(self):
        answers = self.answers()
        answers.pop("taxable_disposition")
        with self.assertRaises(DiagnosticError):
            form_calcs.run("8611", self.screen(), answers, reviewed=True)


class Form4137AdapterTests(unittest.TestCase):
    def test_employer_rows_reach_lines(self):
        screen = {"4137:p1:w3": "Cafe", "4137:p1:w4": "12-3456789", "4137:p1:w5": "12000", "4137:p1:w6": "9000",
                  "4137:p1:w7": "Diner", "4137:p1:w8": "98-7654321", "4137:p1:w9": "5000", "4137:p1:w10": "5000",
                  "4137:p1:5": "200", "4137:p1:8": "30000"}
        result, page = form_calcs.run("4137", screen, {}, reviewed=True)
        self.assertEqual(page, 1)
        lines = result["lines"]
        self.assertEqual((lines["2"], lines["3"], lines["4"], lines["6"], lines["10"], lines["13"]),
                         ("17000.00", "14000.00", "3000.00", "2800.00", "2800.00", "214.20"))
        values, _ = entry_values("4137", result)
        self.assertEqual(values["4137:p1:13"], "214.20")
        self.assertNotIn("7", lines)
        result, _ = form_calcs.run("4137", {k: v for k, v in screen.items() if not k.endswith(("w7", "w8", "w9", "w10"))},
                                   {"government_tips_145_only": "1800"}, reviewed=True)
        self.assertEqual(result["lines"]["10"], "1000.00")

    def test_missing_reported_tips_is_refused(self):
        with self.assertRaises(DiagnosticError):
            form_calcs.run("4137", {"4137:p1:w3": "Cafe", "4137:p1:w5": "12000"}, {}, reviewed=True)


class Form8919AdapterTests(unittest.TestCase):
    def test_firm_row_and_wages_reach_lines(self):
        screen = {"8919:p1:w3": "Firm", "8919:p1:w4": "12-3456789", "8919:p1:w5": "G", "8919:p1:w6": "",
                  "8919:p1:w7": "40000", "8919:p1:cb1": "X", "8919:p1:8": "150000"}
        result, page = form_calcs.run("8919", screen, {}, reviewed=True)
        self.assertEqual(page, 1)
        self.assertEqual((result["lines"]["9"], result["lines"]["11"], result["lines"]["13"]),
                         ("26100.00", "1618.20", "2198.20"))
        values, _ = entry_values("8919", result)
        self.assertEqual(values["8919:p1:13"], "2198.20")
        self.assertNotIn("7", result["lines"])
        result, _ = form_calcs.run("8919", screen, {"form4137_line10": "2800"}, reviewed=True)
        self.assertEqual(result["lines"]["8"], "152800.00")

    def test_missing_reason_code_is_refused(self):
        with self.assertRaises(DiagnosticError):
            form_calcs.run("8919", {"8919:p1:w3": "Firm", "8919:p1:w7": "40000"}, {}, reviewed=True)


class Form8959AdapterTests(unittest.TestCase):
    def test_mfj_source_lines_reach_screen(self):
        screen = {"8959:p1:1": "240000", "8959:p1:2": "5000", "8959:p1:3": "10000", "8959:p1:8": "30000",
                  "8959:p1:19": "3525"}
        result, page = form_calcs.run("8959", screen, {"filing_status": "mfj"}, reviewed=True)
        self.assertEqual(page, 1)
        lines = result["lines"]
        self.assertEqual((lines["4"], lines["6"], lines["7"], lines["13"], lines["18"], lines["24"]),
                         ("255000.00", "5000.00", "45.00", "270.00", "315.00", "45.00"))
        self.assertTrue(result["required"])
        values, _ = entry_values("8959", result)
        self.assertEqual(values["8959:p1:18"], "315.00")

    def test_missing_filing_status_is_refused(self):
        with self.assertRaises(DiagnosticError):
            form_calcs.run("8959", {"8959:p1:1": "240000"}, {}, reviewed=True)


class Form4868AdapterTests(unittest.TestCase):
    def test_balance_due_reaches_line_6(self):
        screen = {"4868:p1:4": "12000", "4868:p1:5": "9000", "4868:p1:7": "3000"}
        result, page = form_calcs.run("4868", screen, {"payment_confirmation": "EFT-12345"}, reviewed=True)
        self.assertEqual(page, 1)
        self.assertEqual(result["lines"], {"6": "3000.00"})
        self.assertEqual(result["extended_due_date"], "2026-10-15")
        self.assertEqual(result["payment_confirmation"], "EFT-12345")
        values, _ = entry_values("4868", result)
        self.assertEqual(values["4868:p1:6"], "3000.00")
        fiscal, _ = form_calcs.run("4868", screen, {"tax_year_end": "2025-06-30"}, reviewed=True)
        self.assertEqual((fiscal["original_due_date"], fiscal["extended_due_date"]), ("2025-10-15", "2026-04-15"))
        boxed, _ = form_calcs.run("4868", dict(screen, **{"4868:p1:cb1": "X"}), {}, reviewed=True)
        self.assertEqual(boxed["automatic_out_of_country_date"], "2026-06-15")

    def test_missing_estimate_is_refused(self):
        with self.assertRaises(DiagnosticError):
            form_calcs.run("4868", {"4868:p1:5": "9000"}, {}, reviewed=True)


class Form2441AdapterTests(unittest.TestCase):
    def screen(self):
        return {"2441:p1:w15": "Kid", "2441:p1:w16": "One", "2441:p1:w17": "123-45-6789", "2441:p1:w18": "4000",
                "2441:p1:w19": "Kid", "2441:p1:w20": "Two", "2441:p1:w21": "987-65-4321", "2441:p1:w22": "3000",
                "2441:p1:4": "50000", "2441:p1:5": "30000", "2441:p1:7": "80000", "2441:p1:10": "9000"}

    def test_two_children_credit_and_ratio_line(self):
        result, page = form_calcs.run("2441", self.screen(),
                                      {"married_filing_jointly": "yes", "married_filing_separately": "no"}, reviewed=True)
        self.assertIsNone(page)
        lines = result["lines"]
        self.assertEqual((lines["3"], lines["6"], lines["8"], lines["9a"], lines["11"]),
                         ("6000.00", "6000.00", "0.20", "1200.00", "1200.00"))
        values, _ = entry_values("2441", result)
        self.assertEqual(values["2441:p1:8"], "0.20")
        self.assertEqual(values["2441:p1:11"], "1200.00")

    def test_benefits_feed_line_31_and_line_30_defaults_to_expense_sum(self):
        screen = dict(self.screen(), **{"2441:p1:4": "60000", "2441:p1:7": "60000", "2441:p1:10": "9999",
                                        "2441:p2:12": "5000", "2441:p2:16": "8000", "2441:p2:18": "60000",
                                        "2441:p2:21": "5000"})
        screen.pop("2441:p1:5")
        result, _ = form_calcs.run("2441", screen,
                                   {"married_filing_jointly": "no", "married_filing_separately": "no",
                                    "sole_prop_partnership": "no"}, reviewed=True)
        lines = result["lines"]
        self.assertEqual((lines["15"], lines["17"], lines["25"], lines["29"], lines["30"], lines["31"]),
                         ("5000.00", "5000.00", "5000.00", "1000.00", "7000.00", "1000.00"))
        self.assertEqual((lines["3"], lines["6"], lines["9a"], lines["11"]),
                         ("1000.00", "1000.00", "200.00", "200.00"))
        self.assertEqual((lines["26"], lines["28"]), ("0.00", "5000.00"))
        values, _ = entry_values("2441", result)
        self.assertEqual(values["2441:p2:31"], "1000.00")
        self.assertEqual(values["2441:p1:11"], "200.00")

    def test_refusals(self):
        with self.assertRaises(DiagnosticError):
            form_calcs.run("2441", self.screen(), {"married_filing_jointly": "yes", "married_filing_separately": "yes"},
                           reviewed=True)
        screen = dict(self.screen(), **{"2441:p2:12": "5000", "2441:p2:16": "8000"})
        with self.assertRaises(DiagnosticError):
            form_calcs.run("2441", screen, {"married_filing_jointly": "yes", "married_filing_separately": "no"}, reviewed=True)
        screen = dict(self.screen(), **{"2441:p2:12": "5000", "2441:p2:16": "8000", "2441:p2:21": "5000"})
        with self.assertRaises(DiagnosticError):
            form_calcs.run("2441", screen, {"married_filing_jointly": "yes", "married_filing_separately": "no",
                                             "sole_prop_partnership": "yes"}, reviewed=True)


if __name__ == "__main__":
    unittest.main()
