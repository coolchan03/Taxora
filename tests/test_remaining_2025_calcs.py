"""Calculate adapters for Schedule EIC, Form 1040-V, Schedule J facts, Forms 1045 and 1139."""
import json
import unittest

from taxora import form1045, form1139, form_calcs
from taxora.print_from_calc import entry_values


def screen_values(form, values):
    return {f"{form}:p1:{line}": text for line, text in values.items()}


def screen_values_p2(form, values):
    return {f"{form}:p2:{line}": text for line, text in values.items()}


class ScheduleEicAdapterTests(unittest.TestCase):
    def run_sei(self, entries, answers):
        result, page = form_calcs.run("1040sei", screen_values("1040sei", entries), answers, reviewed=True)
        values, unmapped = entry_values("1040sei", result, page=page)
        return result, values, unmapped

    def test_born_after_2006_skips_4a_and_4b(self):
        entries = {"w3": "Child One", "w9": "2", "w10": "0", "w11": "1", "w12": "5", "w24": "12"}
        answers = {"child_1_younger": "yes", "child_1_student": "no", "child_1_disabled": "no"}
        result, values, unmapped = self.run_sei(entries, answers)
        self.assertEqual([result[f"cb{n}"] for n in range(1, 13)], [""] * 12)
        self.assertEqual(values["1040sei:p1:cb1"], "")
        self.assertEqual(unmapped, [])

    def test_student_under_24_checks_4a_yes(self):
        entries = {"w4": "Child Two", "w13": "2", "w14": "0", "w15": "0", "w16": "5", "w25": "12"}
        answers = {"child_2_younger": "yes", "child_2_student": "yes", "child_2_disabled": "no"}
        result, values, unmapped = self.run_sei(entries, answers)
        self.assertEqual(result["cb3"], "X")
        self.assertEqual(result["cb9"], "")
        self.assertEqual(result["cb10"], "")
        self.assertEqual(unmapped, [])

    def test_disabled_child_checks_4a_no_then_4b_yes(self):
        entries = {"w5": "Child Three", "w17": "2", "w18": "0", "w19": "0", "w20": "4", "w26": "12"}
        answers = {"child_3_younger": "yes", "child_3_student": "no", "child_3_disabled": "yes"}
        result, values, unmapped = self.run_sei(entries, answers)
        self.assertEqual(result["cb6"], "X")
        self.assertEqual(result["cb11"], "X")
        self.assertEqual(unmapped, [])

    def test_missing_facts_refuses(self):
        entries = {"w3": "Child One", "w9": "2", "w10": "0", "w11": "0", "w12": "5"}
        with self.assertRaises(ValueError):
            self.run_sei(entries, {"child_1_younger": "yes"})

    def test_incomplete_birth_year_refuses(self):
        with self.assertRaises(ValueError):
            self.run_sei({"w3": "Child One", "w9": "2", "w10": "0"},
                         {"child_1_younger": "yes", "child_1_student": "yes", "child_1_disabled": "no"})


class Form1040VAdapterTests(unittest.TestCase):
    def test_amount_is_formatted(self):
        result, page = form_calcs.run("1040v", {"1040v:p1:3": "1234.5"}, {}, reviewed=True)
        self.assertEqual(result, {"3": "1234.50"})
        self.assertEqual(entry_values("1040v", result, page=page)[0], {"1040v:p1:3": "1234.50"})

    def test_blank_line_uses_reviewed_amount_due(self):
        result, page = form_calcs.run("1040v", {}, {"amount_due": "99"}, reviewed=True)
        self.assertEqual(result, {"3": "99.00"})

    def test_blank_both_refuses(self):
        with self.assertRaises(ValueError):
            form_calcs.run("1040v", {}, {}, reviewed=True)

    def test_zero_or_bad_amount_refuses(self):
        for text in ("0", "-5", "12.345"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                form_calcs.run("1040v", {"1040v:p1:3": text}, {}, reviewed=True)


class ScheduleJAdapterTests(unittest.TestCase):
    ENTRIES = {"1040sj:p1:1": "100000", "1040sj:p1:2a": "30000", "1040sj:p1:2b": "30000",
               "1040sj:p1:2c": "0", "1040sj:p1:5": "60000", "1040sj:p1:9": "70000",
               "1040sj:p1:13": "80000", "1040sj:p1:19": "8000", "1040sj:p1:20": "10000",
               "1040sj:p1:21": "12000"}

    def facts(self):
        return {str(year): {"qualified_dividends": "0", "schedule_d_15": "0", "schedule_d_16": "0",
                            "schedule_d_18": "0", "schedule_d_19": "0"}
                for year in (2022, 2023, 2024, 2025)}

    def test_capital_gain_path_needs_year_facts(self):
        with self.assertRaises(ValueError):
            form_calcs.run("1040sj", self.ENTRIES, {"filing_status": "single"}, reviewed=True)

    def test_capital_gain_path_writes_worksheet_tax_lines(self):
        result, page = form_calcs.run("1040sj", self.ENTRIES,
                                      {"filing_status": "single", "year_facts": json.dumps(self.facts())},
                                      reviewed=True)
        self.assertTrue(result["schedule_d_tax_worksheet_required"])
        self.assertEqual(sorted(result["sdtw"]), ["2022", "2023", "2024"])
        values, unmapped = entry_values("1040sj", result, page=page)
        for line in ("4", "8", "12", "16"):
            self.assertIn(f"1040sj:p1:{line}", values)
        self.assertNotIn("review_note", result)


class Forms1045And1139AdapterTests(unittest.TestCase):
    def columns_1045(self):
        return {
            "11.y1b": "50000", "12.y1b": "15000", "14.y1b": "0", "16.y1b": "4000",
            "11.y1a": "40000", "12.y1a": "15000", "14.y1a": "0", "16.y1a": "2500",
        }

    def test_form1045_calculate_writes_claim_and_computed_lines(self):
        entries = {"1045:p1:1a": "20000", **screen_values("1045", self.columns_1045()), "1045:p2:33": "300"}
        result, page = form_calcs.run("1045", entries, {}, reviewed=True)
        values, unmapped = entry_values("1045", result, page=page)
        self.assertEqual(values["1045:p1:1a"], "20000.00")
        self.assertEqual(values["1045:p1:13.y1b"], "35000.00")
        self.assertEqual(values["1045:p2:32.y1b"], "1500.00")
        self.assertEqual(values["1045:p2:33"], "300.00")
        self.assertEqual(unmapped, [])

    def test_form1045_letter_detail_json_and_eligibility(self):
        attachments = {key: "attached" for key in form1045.ATTACHMENT_KEYS}
        detail = {"attachments": attachments, "details": {"line16_tax_method": "2025 Tax Table"}}
        entries = {"1045:p1:1a": "20000", **screen_values("1045", self.columns_1045())}
        answers = {"letter_detail": json.dumps(detail)}
        result, page = form_calcs.run("1045", entries, answers, reviewed=True)
        self.assertIn("32.y1b", result)
        with self.assertRaises(ValueError):
            form_calcs.run("1045", entries, {
                "claimant": "individual", "loss_year_end": "2025-12-31", "filing_date": "2026-12-31",
                "original_return_filing_date": "2026-04-15", "nol_kind": "none"}, reviewed=True)

    def test_form1139_calculate_writes_claim_and_computed_lines(self):
        entries = {"1139:p1:1a": "30000",
                   **screen_values_p2("1139", {"11.y1b": "80000", "12.y1b": "0", "14.y1b": "0", "16.y1b": "16800",
                                               "11.y1a": "80000", "12.y1a": "0", "14.y1a": "30000", "16.y1a": "7500"}),
                   "1139:p2:29": "100"}
        result, page = form_calcs.run("1139", entries, {}, reviewed=True)
        values, unmapped = entry_values("1139", result, page=page)
        self.assertEqual(values["1139:p1:1a"], "30000.00")
        self.assertEqual(values["1139:p2:27.y1a"], "7500.00")
        self.assertEqual(values["1139:p2:28.y1b"], "9300.00")
        self.assertEqual(values["1139:p2:29"], "100.00")
        self.assertEqual(unmapped, [])

    def test_form1139_letter_1d_and_detail(self):
        attachments = {key: "attached" for key in form1139.ATTACHMENT_KEYS}
        entries = {"1139:p1:1a": "100", "1139:p1:1d": "500", "1139:p2:11.y1b": "1000", "1139:p2:12.y1b": "0",
                   "1139:p2:14.y1b": "0", "1139:p2:11.y1a": "1000", "1139:p2:12.y1a": "0",
                   "1139:p2:14.y1a": "100"}
        answers = {"letter_detail": json.dumps({"attachments": attachments, "details": {}})}
        result, page = form_calcs.run("1139", entries, answers, reviewed=True)
        self.assertEqual(result["1d"], "500.00")
        self.assertEqual(result["15.y1a"], "900.00")

    def test_missing_year_columns_refuses(self):
        with self.assertRaises(ValueError):
            form_calcs.run("1045", {"1045:p1:1a": "100"}, {}, reviewed=True)
        with self.assertRaises(ValueError):
            form_calcs.run("1139", {"1139:p1:1a": "100"}, {}, reviewed=True)


if __name__ == "__main__":
    unittest.main()
