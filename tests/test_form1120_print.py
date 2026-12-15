"""Printable Form 1120 (2025) print model. Synthetic values only.

Captions are the printed 2025 Form 1120 captions (irs-prior/f1120--2025.pdf).
"""
import unittest

from taxora import form1120_print as p


PAGE1_KEYS = ["1a", "1b", "1c", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12",
              "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25",
              "26", "27", "28", "29a", "29b", "29c", "30", "31", "32", "33", "34", "35",
              "36", "37a", "37b"]


class Page1CaptionTests(unittest.TestCase):
    def test_page1_keys_in_printed_order(self):
        self.assertEqual([k for k, _ in p.PAGE1_LINES], PAGE1_KEYS)

    def test_page1_captions_are_printed_text(self):
        captions = dict(p.PAGE1_LINES)
        self.assertEqual(captions["1c"], "Balance. Subtract line 1b from line 1a")
        self.assertEqual(captions["28"],
                         "Taxable income before net operating loss deduction and special deductions. "
                         "Subtract line 27 from line 11.")
        self.assertEqual(captions["31"], "Total tax (Schedule J, line 12)")
        self.assertEqual(captions["37b"], "Refunded")

    def test_no_empty_captions(self):
        for key, caption in p.PAGE1_LINES:
            self.assertTrue(caption.strip(), key)


class RefusalTests(unittest.TestCase):
    def test_unknown_line_key_is_refused(self):
        with self.assertRaises(ValueError):
            p.build_page1({"99": "1.00"})

    def test_key_without_caption_is_refused(self):
        captions = dict(p.PAGE1_LINES)
        del captions["31"]
        with self.assertRaises(ValueError):
            p.build_section("Page 1", p.PAGE1_LINES, {"31": "5.00"}, captions=captions)

    def test_printed_key_missing_from_caption_table_is_refused(self):
        captions = dict(p.PAGE1_LINES)
        del captions["36"]
        with self.assertRaises(ValueError):
            p.build_section("Page 1", p.PAGE1_LINES, {}, captions=captions)

    def test_bad_money_is_refused(self):
        with self.assertRaises(ValueError):
            p.build_page1({"1a": "12.345"})

    def test_missing_value_prints_missing_not_zero(self):
        section = p.build_page1({"1a": "1000.00"})
        by_key = {line["key"]: line for line in section["lines"]}
        self.assertEqual(by_key["1b"]["value"], "MISSING")
        self.assertNotEqual(by_key["1b"]["value"], "0.00")
        self.assertFalse(section["complete"])
        self.assertIn("1b", section["missing"])

    def test_values_are_exact_money_strings(self):
        section = p.build_page1({"1a": "1234.5"})
        by_key = {line["key"]: line for line in section["lines"]}
        self.assertEqual(by_key["1a"]["value"], "1234.50")

    def test_complete_when_every_printed_line_has_value(self):
        values = {k: "0.00" for k in PAGE1_KEYS}
        section = p.build_page1(values)
        self.assertTrue(section["complete"])
        self.assertEqual(section["missing"], [])


class OrderAndSectionTests(unittest.TestCase):
    def test_sections_in_form_order(self):
        doc = p.build_form1120(page1={"1a": "10.00"}, schedule_j={"1a": "2.10"},
                               schedule_l={}, m1={}, m2={}, attachments=[], tax_year=2025)
        self.assertEqual([s["title"] for s in doc["sections"]],
                         ["Page 1", "Schedule J", "Schedule L", "Schedule M-1", "Schedule M-2"])

    def test_schedule_j_captions(self):
        section = p.build_schedule_j({})
        keys = [line["key"] for line in section["lines"]]
        self.assertEqual(keys[0], "1a")
        self.assertIn("12", keys)
        by_key = {line["key"]: line["caption"] for line in section["lines"]}
        self.assertEqual(by_key["1a"], "Income tax (see instructions)")
        self.assertEqual(by_key["12"],
                         "Total tax. Subtract the sum of lines 11b and 11c from 11a. "
                         "Enter here and on page 1, line 31")

    def test_schedule_l_two_columns(self):
        section = p.build_schedule_l({"1": {"c": "500.00", "d": "700.00"},
                                      "16": {"c": "0.00"}})
        by_key = {line["key"]: line for line in section["lines"]}
        self.assertEqual(by_key["1"]["beginning"], "500.00")
        self.assertEqual(by_key["1"]["end"], "700.00")
        self.assertEqual(by_key["16"]["beginning"], "0.00")
        self.assertEqual(by_key["16"]["end"], "MISSING")
        self.assertEqual(by_key["1"]["caption"], "Cash")

    def test_schedule_l_rejects_unknown_column(self):
        with self.assertRaises(ValueError):
            p.build_schedule_l({"1": {"x": "1.00"}})

    def test_m1_and_m2_captions(self):
        m1 = p.build_schedule_m1({"1": "100.00"})
        m2 = p.build_schedule_m2({"1": "50.00"})
        self.assertEqual([l["key"] for l in m1["lines"]][:3], ["1", "2", "3"])
        self.assertEqual(m1["lines"][0]["caption"], "Net income (loss) per books")
        self.assertEqual(m2["lines"][0]["caption"], "Balance at beginning of year")
        self.assertEqual(m2["lines"][0]["value"], "50.00")


class AttachmentTests(unittest.TestCase):
    def test_attachment_cited_by_printed_caption_is_listed(self):
        att = p.build_attachments([("Form 8990", "K24")])
        self.assertEqual(att, [{"form": "Form 8990", "cited_on": "Schedule K, line 24"}])

    def test_attachment_not_named_by_printed_caption_is_refused(self):
        # Form 8949 is not named in any printed 2025 Form 1120 caption.
        with self.assertRaises(ValueError):
            p.build_attachments([("Form 8949", "K24")])

    def test_attachment_cited_on_wrong_line_is_refused(self):
        with self.assertRaises(ValueError):
            p.build_attachments([("Form 4797", "1a")])

    def test_attachment_cited_on_unknown_line_is_refused(self):
        with self.assertRaises(ValueError):
            p.build_attachments([("Form 3800", "99")])

    def test_attachment_list_in_form_order_and_deduplicated(self):
        att = p.build_attachments([("Form 4797", "9"), ("Form 4562", "20"),
                                   ("Form 4797", "9")])
        self.assertEqual([a["form"] for a in att], ["Form 4797", "Form 4562"])

    def test_form_document_carries_attachments(self):
        doc = p.build_form1120(page1={}, schedule_j={}, schedule_l={}, m1={}, m2={},
                               attachments=[("Form 8990", "K24")], tax_year=2025)
        self.assertEqual(doc["attachments"][0]["form"], "Form 8990")
        self.assertFalse(doc["complete"])


class RenderTests(unittest.TestCase):
    def test_text_render_contains_captions_and_values(self):
        doc = p.build_form1120(page1={"1a": "1000.00", "1b": "0.00", "1c": "1000.00"},
                               schedule_j={}, schedule_l={}, m1={}, m2={},
                               attachments=[], tax_year=2025, entity_name="SYNTHETIC CORP",
                               ein="00-0000000")
        text = p.render_text(doc)
        self.assertIn("Balance. Subtract line 1b from line 1a", text)
        self.assertIn("1000.00", text)
        self.assertIn("DRAFT", text)
        self.assertIn("MISSING", text)

    def test_text_render_lists_attachments(self):
        doc = p.build_form1120(page1={}, schedule_j={}, schedule_l={}, m1={}, m2={},
                               attachments=[("Form 8990", "K24")], tax_year=2025)
        self.assertIn("Form 8990", p.render_text(doc))

    def test_calculated_result_prints_schedule_j_line12_and_form1120_line31(self):
        from taxora.form1120_chain import compute
        from tests.test_form1120_chain import BASE as INPUTS
        result = compute(**{**INPUTS, "payments": "80000.00",
                           "schedule_j_inputs": {"credit_lines": {"5a": "1000.00"}}})
        doc = p.build_calculated_form1120(result, schedule_l={}, m1={}, m2={}, attachments=[])
        page1 = next(s for s in doc["sections"] if s["title"] == "Page 1")
        schedule_j = next(s for s in doc["sections"] if s["title"] == "Schedule J")
        self.assertEqual(next(line for line in page1["lines"] if line["key"] == "31")["value"],
                         "82580.00")
        self.assertEqual(next(line for line in schedule_j["lines"] if line["key"] == "12")["value"],
                         "82580.00")
        self.assertFalse(doc["complete"])
        self.assertTrue(doc["draft"])

    def test_calculated_result_rejects_schedule_j_reconciliation_mismatch(self):
        with self.assertRaisesRegex(ValueError, "does not reconcile"):
            p.build_calculated_form1120({"31": "10.00", "schedule_j": {"12": "11.00"}},
                                        schedule_l={}, m1={}, m2={}, attachments=[])

    def test_calculated_result_prints_reconciled_schedule_j_payment_total(self):
        from taxora.form1120_chain import compute
        from tests.test_form1120_chain import BASE as INPUTS
        payment_lines = {key: "0.00" for key in
                         ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        payment_lines["14"] = "80000.00"
        result = compute(**{**INPUTS, "payments": "80000.00",
                            "schedule_j_inputs": {"payment_lines": payment_lines}})
        doc = p.build_calculated_form1120(result, schedule_l={}, m1={}, m2={}, attachments=[])
        page1 = next(s for s in doc["sections"] if s["title"] == "Page 1")
        schedule_j = next(s for s in doc["sections"] if s["title"] == "Schedule J")
        self.assertEqual(next(line for line in page1["lines"] if line["key"] == "33")["value"],
                         "80000.00")
        self.assertEqual(next(line for line in schedule_j["lines"] if line["key"] == "23")["value"],
                         "80000.00")

    def test_form8611_recapture_prints_on_schedule_j_and_cites_attachment(self):
        from taxora.form1120_chain import compute
        from tests.test_form1120_chain import BASE as INPUTS
        from tests.test_hoa_form8611 import workpaper
        result = compute(**{**INPUTS, "schedule_j_inputs": {
            "form_8611": [workpaper(unused_credits="0", unused_basis_addition_credits="0",
                                     interest="0")]}})
        doc = p.build_calculated_form1120(result, schedule_l={}, m1={}, m2={}, attachments=[])
        schedule_j = next(s for s in doc["sections"] if s["title"] == "Schedule J")
        self.assertEqual(next(line for line in schedule_j["lines"] if line["key"] == "9b")["value"],
                         "79.82")
        self.assertIn({"form": "Form 8611", "cited_on": "Schedule J, line 9b"}, doc["attachments"])


class ScheduleCPrintTests(unittest.TestCase):
    def test_supported_utility_dividend_lines_have_print_captions(self):
        section = p.build_schedule_c_supported({"4a": "1000.00", "4c": "233.00",
                                                "5a": "1000.00", "5c": "267.00"})
        values = {line["key"]: line["value"] for line in section["lines"]}
        self.assertEqual((values["4a"], values["4c"], values["5a"], values["5c"]),
                         ("1000.00", "233.00", "1000.00", "267.00"))
        self.assertIn("23.3%", next(line["caption"] for line in section["lines"] if line["key"] == "4c"))
        self.assertIn("26.7%", next(line["caption"] for line in section["lines"] if line["key"] == "5c"))

    def test_supported_foreign_dividend_lines_are_printed(self):
        section = p.build_schedule_c_supported({"6a": "1000.00", "6c": "500.00",
                                                "7a": "1000.00", "7c": "650.00"})
        values = {line["key"]: line["value"] for line in section["lines"]}
        self.assertEqual((values["6a"], values["6c"], values["7a"], values["7c"]),
                         ("1000.00", "500.00", "1000.00", "650.00"))

    def test_wholly_owned_subsidiary_dividend_lines_are_printed(self):
        section = p.build_schedule_c_supported({"8a": "1000.00", "8c": "1000.00"})
        values = {line["key"]: line["value"] for line in section["lines"]}
        self.assertEqual((values["8a"], values["8c"]), ("1000.00", "1000.00"))

    def test_section_245a_line_13_is_printed(self):
        section = p.build_schedule_c_supported({"13a": "1000.00", "13c": "1000.00"})
        values = {line["key"]: line["value"] for line in section["lines"]}
        self.assertEqual((values["13a"], values["13c"]), ("1000.00", "1000.00"))

    def test_qualifying_fsc_line_12_is_printed(self):
        section = p.build_schedule_c_supported({"12a": "1000.00", "12c": "1000.00"})
        values = {line["key"]: line["value"] for line in section["lines"]}
        self.assertEqual((values["12a"], values["12c"]), ("1000.00", "1000.00"))

    def test_calculated_schedule_c_summary_is_included_in_return_print(self):
        from taxora.form1120_chain import compute
        from tests.test_form1120_chain import BASE as INPUTS
        from tests.test_form1120_schedule_c import workpaper
        result = compute(**{**INPUTS, "dividends": "200000.00", "special_deductions": "115000.00",
                           "schedule_c_inputs": workpaper()})
        doc = p.build_calculated_form1120(result, schedule_l={}, m1={}, m2={}, attachments=[])
        self.assertEqual(doc["sections"][1]["title"],
                         "Schedule C - supported domestic dividend lines")
        line9 = next(row for row in doc["sections"][1]["lines"] if row["key"] == "9")
        self.assertEqual(line9["value"], "115000.00")

    def test_form8993_is_listed_and_cited_by_calculated_schedule_c(self):
        from taxora.form1120_chain import compute
        from tests.test_form1120_chain import BASE as INPUTS
        from tests.test_form1120_schedule_c import workpaper
        from tests.test_form8993 import workpaper as section250_workpaper
        dividends = workpaper()
        dividends["dividends"] = []
        section250 = section250_workpaper()
        section250["exclusions"] = {key: "0.00" for key in section250["exclusions"]}
        section250["dei_allocable_deductions"] = "0.00"
        section250["qbai"] = "0.00"
        section250["foreign_receipts"] = {"general": "100000.00", "intangible": "0.00", "services": "0.00"}
        section250["foreign_cogs"] = {"general": "0.00", "intangible": "0.00", "services": "0.00"}
        section250["foreign_allocable_deductions"] = {"general": "0.00", "intangible": "0.00", "services": "0.00"}
        section250["interest_deductions"] = section250["research_deductions"] = "0.00"
        section250["other_apportioned_deductions"] = "0.00"
        section250["gilti_inclusion"] = section250["section78_gilti_grossup"] = "0.00"
        result = compute(**{**INPUTS, "dividends": "0.00", "special_deductions": "37500.00",
                           "schedule_c_inputs": dividends,
                           "form8993_inputs": {"workpaper": section250,
                                                "taxable_income_without_section250": "393000.00"}})
        doc = p.build_calculated_form1120(result, schedule_l={}, m1={}, m2={}, attachments=[])
        self.assertIn({"form": "Form 8993", "cited_on": "Schedule C, line 22"}, doc["attachments"])
        schedule_c = doc["sections"][1]
        self.assertEqual(next(row for row in schedule_c["lines"] if row["key"] == "22")["value"],
                         "37500.00")


if __name__ == "__main__":
    unittest.main()
