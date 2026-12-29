"""Focused tests for the Form 1045 and 1139 lettered line 1 and attachment workpapers."""
import copy
import unittest

from taxora import form1045, form1139
from taxora.diagnostics import DiagnosticError


def year(label, before, after):
    return {"label": label, "before": before, "after": after}


def confirmations(module, **overrides):
    values = {key: "not_applicable" for key in module.ATTACHMENT_KEYS}
    values.update(overrides)
    return values


class Form1045LetterDetailTests(unittest.TestCase):
    def base_result(self):
        # Unused credit only: lines 10-15 are skipped and no line 16 detail is needed.
        return form1045.calculate(
            columns=[year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})],
            claim={"1b": "1200"}, reviewed=True)

    def test_letters_and_official_attachment_list(self):
        attachments = confirmations(form1045, line1b_computation="attached")
        detail = form1045.letter_detail(
            columns=[year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})],
            claim={"1b": "1200"}, attachments=attachments, reviewed=True)
        claims = {item["line"]: item for item in detail["claims"]}
        self.assertEqual(list(claims), ["1a", "1b", "1c"])
        self.assertEqual(claims["1a"]["description"], "Net operating loss (NOL) (Form 172)")
        self.assertEqual(claims["1b"]["description"], "Unused general business credit")
        self.assertEqual(claims["1c"]["description"], "Net section 1256 contracts loss")
        self.assertEqual((claims["1a"]["selected"], claims["1b"]["selected"], claims["1c"]["selected"]),
                         (False, True, False))
        self.assertEqual(claims["1b"]["amount"], "1200.00")
        self.assertIn("line1b_computation", detail["attachment_confirmations"])
        self.assertEqual([item["key"] for item in detail["what_to_attach"]],
                         ["individual_return", "form_4952", "form_461", "k1_k2_k3",
                          "extension_application", "form_8886", "form_8302",
                          "amtnol_atnold_calculation", "form_6251", "allocation_schedules",
                          "election_statement", "carryback_forms", "refigured_forms",
                          "estate_trust_return"])
        requirements = {item["key"]: item for item in detail["line_requirements"]}
        self.assertTrue(requirements["line1b_computation"]["triggered"])
        self.assertEqual(requirements["line1b_computation"]["status"], "attached")
        self.assertFalse(requirements["line1c_forms_6781_schedule_d"]["triggered"])
        self.assertFalse(requirements["line33_computation"]["triggered"])
        self.assertTrue(detail["reviewed"])

    def test_calculate_attaches_detail_only_when_given(self):
        plain = self.base_result()
        self.assertNotIn("letter_detail", plain)
        attachments = confirmations(form1045, line1b_computation="attached")
        with_detail = form1045.calculate(
            columns=[year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})],
            claim={"1b": "1200"}, reviewed=True,
            detail={"attachments": attachments, "details": {}})
        self.assertEqual(with_detail["letter_detail"]["form"], "Form 1045")
        self.assertEqual(with_detail["columns"], plain["columns"])
        self.assertEqual(with_detail["refund_total"], plain["refund_total"])

    def test_line_1b_computation_is_required_when_selected(self):
        attachments = confirmations(form1045)
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(
                columns=[year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})],
                claim={"1b": "1200"}, attachments=attachments, reviewed=True)

    def test_unknown_or_blank_claim_refused(self):
        attachments = confirmations(form1045, line1b_computation="attached")
        columns = [year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})]
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1b": "1200", "1d": "1"},
                                   attachments=attachments, reviewed=True)
        for bad in (None, "", "  "):
            with self.subTest(bad=bad):
                with self.assertRaises(DiagnosticError):
                    form1045.letter_detail(columns=columns, claim={"1b": bad},
                                           attachments=attachments, reviewed=True)

    def test_attachment_review_must_be_complete_and_reviewed(self):
        columns = [year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})]
        good = confirmations(form1045, line1b_computation="attached")
        missing = copy.copy(good)
        missing.pop("form_4952")
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1b": "1200"}, attachments=missing, reviewed=True)
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1b": "1200"},
                                   attachments=dict(good, form_4952="maybe"), reviewed=True)
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1b": "1200"},
                                   attachments=dict(good, extra="attached"), reviewed=True)
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1b": "1200"}, attachments=good, reviewed=False)

    def test_individual_and_estate_return_confirmations(self):
        columns = [year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})]
        attachments = confirmations(form1045, line1b_computation="attached")
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1b": "1200"}, attachments=attachments,
                                   claimant="individual", reviewed=True)
        r = form1045.letter_detail(
            columns=columns, claim={"1b": "1200"}, claimant="individual", reviewed=True,
            attachments=dict(attachments, individual_return="attached"))
        self.assertEqual(r["claimant"], "individual")
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1b": "1200"}, attachments=attachments,
                                   claimant="estate", reviewed=True)

    def test_line_16_22_and_29_details_are_required(self):
        columns = [year("2024",
                        {"11": "30000", "12": "0", "14": "0", "16": "3000", "22": "100", "29": "50"},
                        {"10": "1000", "11": "29000", "12": "0", "14": "0", "16": "2800",
                         "22": "100", "29": "50"})]
        attachments = confirmations(form1045, line1b_computation="not_applicable")
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1a": "1000"}, attachments=attachments,
                                   reviewed=True)
        partial = {"line16_tax_method": "Tax Computation Worksheet—2024", "line22_credits": "EIC"}
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1a": "1000"}, attachments=attachments,
                                   details=partial, reviewed=True)
        detail = form1045.letter_detail(
            columns=columns, claim={"1a": "1000"}, attachments=attachments, reviewed=True,
            details=dict(partial, line29_taxes="Recapture taxes"))
        self.assertEqual(detail["details"],
                         {"line16_tax_method": "Tax Computation Worksheet—2024",
                          "line22_credits": "EIC", "line29_taxes": "Recapture taxes"})
        triggered = {item["key"] for item in detail["line_requirements"] if item["triggered"]}
        self.assertEqual(triggered, set())

    def test_line_33_computation_required(self):
        columns = [year("2024", {"16": "3000", "20": "0"}, {"16": "3000", "20": "1200"})]
        attachments = confirmations(form1045, line1b_computation="attached")
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1b": "1200"},
                                   claim_of_right_overpayment="300", attachments=attachments, reviewed=True)
        detail = form1045.letter_detail(
            columns=columns, claim={"1b": "1200"}, claim_of_right_overpayment="300",
            attachments=dict(attachments, line33_computation="attached"), reviewed=True)
        requirements = {item["key"]: item for item in detail["line_requirements"]}
        self.assertTrue(requirements["line33_computation"]["triggered"])
        self.assertEqual(requirements["line33_computation"]["status"], "attached")

    def test_form_8302_required_at_one_million_refund(self):
        columns = [year("2024",
                        {"11": "3000000", "12": "0", "14": "0", "16": "2000000"},
                        {"10": "1000000", "11": "2000000", "12": "0", "14": "0", "16": "1000000"})]
        attachments = confirmations(form1045, line1b_computation="not_applicable")
        details = {"line16_tax_method": "Tax Computation Worksheet—2024"}
        with self.assertRaises(DiagnosticError):
            form1045.letter_detail(columns=columns, claim={"1a": "1000000"},
                                   attachments=attachments, details=details, reviewed=True)
        detail = form1045.letter_detail(
            columns=columns, claim={"1a": "1000000"}, details=details, reviewed=True,
            attachments=dict(attachments, form_8302="attached"))
        what = {item["key"]: item for item in detail["what_to_attach"]}
        self.assertEqual(what["form_8302"]["status"], "attached")


class Form1139LetterDetailTests(unittest.TestCase):
    def base_columns(self, label="2024"):
        return [year(label, {"11": "20000", "12": "0", "14": "0", "16": "3000"},
                     {"11": "10000", "12": "0", "14": "5000", "16": "1200"})]

    def test_letters_and_official_attachment_list(self):
        columns = [year("2024", {"16": "5000", "20": "0"}, {"16": "5000", "20": "3000"})]
        attachments = confirmations(form1139, line1c_credit_form="attached",
                                    line16_tax_computation="attached",
                                    line20_credit_forms="attached")
        detail = form1139.letter_detail(columns=columns, claim={"1c": "3000"},
                                        attachments=attachments, reviewed=True)
        claims = {item["line"]: item for item in detail["claims"]}
        self.assertEqual(list(claims), ["1a", "1b", "1c", "1d"])
        self.assertEqual(claims["1a"]["description"], "Net operating loss (NOL)")
        self.assertEqual(claims["1b"]["description"], "Net capital loss")
        self.assertEqual(claims["1c"]["description"], "Unused general business credit")
        self.assertEqual(claims["1d"]["description"], "Other")
        self.assertTrue(claims["1c"]["selected"])
        self.assertFalse(claims["1d"]["selected"])
        self.assertEqual([item["key"] for item in detail["what_to_attach"]],
                         ["tax_return_first_two_pages", "carryback_forms", "form_8886",
                          "election_statement", "carryback_year_forms"])
        requirements = {item["key"]: item for item in detail["line_requirements"]}
        self.assertTrue(requirements["line1c_credit_form"]["triggered"])
        self.assertTrue(requirements["line16_tax_computation"]["triggered"])
        self.assertTrue(requirements["line20_credit_forms"]["triggered"])
        self.assertFalse(requirements["line21_credit_statement"]["triggered"])
        self.assertFalse(requirements["line29_computation"]["triggered"])

    def test_missing_line_attachment_refused(self):
        columns = [year("2024", {"16": "5000", "20": "0"}, {"16": "5000", "20": "3000"})]
        for key in ("line1c_credit_form", "line16_tax_computation", "line20_credit_forms"):
            attachments = confirmations(form1139,
                                        line1c_credit_form="attached",
                                        line16_tax_computation="attached",
                                        line20_credit_forms="attached")
            attachments[key] = "not_applicable"
            with self.subTest(key=key):
                with self.assertRaises(DiagnosticError):
                    form1139.letter_detail(columns=columns, claim={"1c": "3000"},
                                           attachments=attachments, reviewed=True)

    def test_line_21_25_29_statements_required(self):
        columns = [year("2024",
                        {"11": "20000", "12": "0", "14": "0", "16": "3000", "21": "100", "25": "50"},
                        {"11": "10000", "12": "0", "14": "5000", "16": "1200", "21": "100", "25": "50"})]
        attachments = confirmations(form1139,
                                    line16_tax_computation="attached",
                                    line21_credit_statement="attached",
                                    line25_tax_statement="attached")
        with self.assertRaises(DiagnosticError):
            form1139.letter_detail(columns=columns, claim={"1a": "5000"},
                                   claim_of_right_overpayment="200", attachments=attachments,
                                   reviewed=True)
        good = dict(attachments, line29_computation="attached")
        detail = form1139.letter_detail(columns=columns, claim={"1a": "5000"},
                                        claim_of_right_overpayment="200", attachments=good,
                                        details={"line21_credits": "Research credit",
                                                 "line25_taxes": "Recapture taxes"}, reviewed=True)
        requirements = {item["key"]: item for item in detail["line_requirements"]}
        for key in ("line21_credit_statement", "line25_tax_statement", "line29_computation"):
            self.assertTrue(requirements[key]["triggered"], key)
            self.assertEqual(requirements[key]["status"], "attached", key)
        self.assertEqual(detail["details"],
                         {"line21_credits": "Research credit", "line25_taxes": "Recapture taxes"})

    def test_line_1d_requires_line_29_computation(self):
        columns = [year("2024", {"16": "0"}, {"16": "0"})]
        attachments = confirmations(form1139)
        with self.assertRaises(DiagnosticError):
            form1139.letter_detail(columns=columns, claim={"1d": "250"},
                                   claim_of_right_overpayment="250", attachments=attachments,
                                   reviewed=True)
        detail = form1139.letter_detail(
            columns=columns, claim={"1d": "250"}, claim_of_right_overpayment="250",
            attachments=dict(attachments, line29_computation="attached"), reviewed=True)
        requirements = {item["key"]: item for item in detail["line_requirements"]}
        self.assertTrue(requirements["line29_computation"]["triggered"])

    def test_form_4626_trigger_uses_carryback_year_label(self):
        columns = [year("2024", {"11": "20000", "12": "0", "14": "0", "16": "3000", "17": "100"},
                        {"11": "10000", "12": "0", "14": "5000", "16": "1200", "17": "100"})]
        attachments = confirmations(form1139, line16_tax_computation="attached")
        with self.assertRaises(DiagnosticError):
            form1139.letter_detail(columns=columns, claim={"1a": "5000"},
                                   attachments=attachments, reviewed=True)
        columns_2020 = [year("2020", {"11": "20000", "12": "0", "14": "0", "16": "3000", "17": "100"},
                             {"11": "10000", "12": "0", "14": "5000", "16": "1200", "17": "100"})]
        detail = form1139.letter_detail(columns=columns_2020, claim={"1a": "5000"},
                                        attachments=attachments, reviewed=True)
        requirements = {item["key"]: item for item in detail["line_requirements"]}
        self.assertFalse(requirements["form_4626_amt"]["triggered"])

    def test_unknown_blank_and_calculate_detail(self):
        columns = [year("2024", {"16": "0"}, {"16": "0"})]
        attachments = confirmations(form1139, line29_computation="attached")
        with self.assertRaises(DiagnosticError):
            form1139.letter_detail(columns=columns, claim={"1d": "250", "9": "1"},
                                   attachments=attachments, reviewed=True)
        for bad in (None, "", "  "):
            with self.subTest(bad=bad):
                with self.assertRaises(DiagnosticError):
                    form1139.letter_detail(columns=columns, claim={"1d": bad},
                                           attachments=attachments, reviewed=True)
        r = form1139.calculate(columns=columns, claim={"1d": "250"},
                               claim_of_right_overpayment="250", reviewed=True,
                               detail={"attachments": attachments})
        self.assertEqual(r["letter_detail"]["form"], "Form 1139")
        self.assertNotIn("letter_detail", form1139.calculate(
            columns=columns, claim={"1d": "250"}, claim_of_right_overpayment="250", reviewed=True))


if __name__ == "__main__":
    unittest.main()
