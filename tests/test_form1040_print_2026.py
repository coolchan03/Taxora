"""2026 review copy: line translation and refusals need no official PDF; the fill test runs when the PDFs are present."""
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from taxora import form1040_print_2026 as p26, print_2026
from taxora.form1040_from_data import form1040_from_data
from taxora.form1040_pdf import build_1040_pdf
from taxora.form8889 import form8889_2026
from taxora.print_set import PrintSetError
from taxora.schedule_se import schedule_se
from tests.test_year_2026_from_data import CHILD, STUDENT, ZERO, one

HAVE_PDFS = all(print_2026.printable(f) for f in print_2026.PRINT_FORMS_2026)


def family(wages="60000"):
    """Child tax credit fully used against tax, so there is no line 28 (no Schedule 3-A)."""
    return form1040_from_data(filing_status="hoh", itemized=False, tax_year=2026,
                              lines=dict(ZERO, **{"1z": wages, "12e": "24150", "25d": "5000"}),
                              child_credits={"filer_tins": ["valid_ssn"], "dependents": [CHILD]})


class Translation(unittest.TestCase):
    def test_qbi_prints_on_13b_and_totals_on_24c_32c(self):
        data = one(qbi={"trades": [{"qbi": "10000", "w2": "0", "ubia": "0", "sstb": False}]})["form1040"]
        lines = p26.form1040_lines(data, {})
        self.assertEqual(lines["13b"], "2000.00")
        self.assertNotIn("13a", lines)
        self.assertNotIn("24b", lines)
        self.assertNotIn("32b", lines)
        self.assertEqual(lines["24a"], lines["24c"])
        self.assertEqual(lines["32c"], "0.00")
        self.assertEqual(lines["11b"], lines["11a"])

    def test_every_translated_line_has_a_box(self):
        p26._page_values("1040", p26.form1040_lines(one()["form1040"], {}))

    def test_refundable_credit_needs_schedule_3a(self):
        with self.assertRaisesRegex(PrintSetError, "Schedule 3-A"):
            p26.form1040_lines(one(education={"students": [STUDENT]})["form1040"], {})

    def test_detail_must_reconcile(self):
        data = one()["form1040"]
        self.assertEqual(p26.form1040_lines(data, {"1a": "50000", "25a": "4000"})["1a"], "50000.00")
        for bad in ({"1a": "1"}, {"25a": "1"}, {"35a": "999999"}, {"16": "1"}):
            with self.assertRaises(PrintSetError):
                p26.form1040_lines(data, bad)

    def test_schedule_8812_values_have_boxes(self):
        r = family()
        values, checks = p26._schedule8812(r, r["form1040"])
        self.assertEqual(values["4"], "1")
        self.assertEqual(values["14"], "2200.00")
        self.assertIn((1, "cb2"), checks)
        p26._page_values("1040s8", values, checks)

    def test_overridden_credit_that_does_not_tie_is_refused(self):
        r = family()
        r["form1040"]["19"] = "1.00"
        with self.assertRaisesRegex(PrintSetError, "does not tie"):
            p26._schedule8812(r, r["form1040"])

    def test_self_employment_and_amt_fill_schedule_2(self):
        r = one(schedule_se=schedule_se(line_1a="0", line_1b="0", line_2="20000", line_5a="0", line_8a="0",
                                        line_8b="0", line_8c="0", optional_method=False, year=2026))
        values = p26._schedule2(r, r["form1040"])
        self.assertEqual(values["4"], r["form1040"]["23"])
        self.assertEqual(values["21"], values["4"])
        p26._page_values("1040s2", values)
        self.assertIn("Schedule SE (Form 1040)", p26.not_printed(r, r["form1040"]))

    def test_missing_reference_pdf_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(PrintSetError, "not in the reference folder"):
                build_1040_pdf(one(), tmp, year=2026)


@unittest.skipUnless(HAVE_PDFS, "pinned 2026 PDFs are not in references/")
class Filled(unittest.TestCase):
    def test_wage_earner(self):
        pdf, manifest = build_1040_pdf(one(), print_2026.REFERENCE_DIR, year=2026)
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1040"])
        self.assertEqual(manifest["pages"], 3)
        pages = PdfReader(BytesIO(pdf)).pages
        self.assertIn("NOT FOR FILING", pages[0].extract_text())
        self.assertIn("3823.00", pages[2].extract_text())

    def test_child_credit_attaches_schedule_8812(self):
        _, manifest = build_1040_pdf(family(), print_2026.REFERENCE_DIR, year=2026)
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1040", "1040s8"])

    def test_a_line_mapping_is_refused(self):
        with self.assertRaisesRegex(PrintSetError, "form1040_from_data"):
            build_1040_pdf({"1a": "1"}, print_2026.REFERENCE_DIR, year=2026)


if __name__ == "__main__":
    unittest.main()


class Schedules(unittest.TestCase):
    """Every computed line of the newly printed schedules has a box in its checked 2026 map."""

    def test_schedule_se_prints_entries_and_results(self):
        r = one(schedule_se=schedule_se(line_1a="0", line_1b="0", line_2="20000", line_5a="0", line_8a="0",
                                        line_8b="0", line_8c="0", optional_method=False, year=2026))
        values, _ = p26._schedule_se(r, r["form1040"])
        self.assertEqual(values["2"], "20000.00")
        p26._page_values("1040sse", values)

    def test_form_8863_ratio_uses_two_boxes(self):
        r = one(education={"students": [STUDENT]})
        values, _ = p26._form8863(r, r["form1040"])
        self.assertEqual(values["p1:w5"] + "." + values["p1:w6"], r["trace"]["form8863"]["lines"]["6"])
        p26._page_values("8863", values)

    def test_schedule_d_loss_is_positive_inside_parentheses(self):
        r = one(capital={"schedule_d": {"line13": "0", "line1a": "-5000"}})
        values, checks = p26._schedule_d(r, r["form1040"])
        self.assertEqual(values["21"], "3000.00")
        self.assertEqual(values["w6"], "-5000.00")
        p26._page_values("1040sd", values, checks)

    def test_form_6251_lines_have_boxes_and_other_adjustments_refuse(self):
        r = one()
        f = {"line" + k: "0.00" for k in ("1a", "1b", "2a", "2b", "2e", "4", "5", "6", "7", "9", "10", "11")}
        r["trace"]["form6251"] = f
        p26._page_values("6251", p26._form6251(r, r["form1040"])[0])
        r["trace"]["form6251"] = dict(f, line4="5.00")
        with self.assertRaisesRegex(PrintSetError, "other adjustments"):
            p26._form6251(r, r["form1040"])

    def test_form_8889_lines_have_boxes(self):
        figured = form8889_2026(months=["self"] * 12, line2="1000")
        p26._page_values("8889", p26._form8889(figured)[0])


class HsaPrint(unittest.TestCase):
    def test_data_path_form8889_lands_on_2026_schedule2_lines(self):
        r = one(hsa=[{"months": ["self"] * 12, "line2": "1000", "line14a": "500"}])
        out = p26._schedule2(r, r["form1040"])
        self.assertEqual((out["13c"], out["14"], out["15"], out["21"]), ("100.00",) * 4)
        p26._page_values("1040s2", out)

    @unittest.skipUnless(HAVE_PDFS, "official 2026 PDFs not present")
    def test_form8889_prints_from_the_result_itself(self):
        r = one(hsa=[{"months": ["self"] * 12, "line2": "1000", "line14a": "500"}])
        _, manifest = p26.build(r, print_2026.REFERENCE_DIR)
        self.assertIn("8889", [f["form"] for f in manifest["forms"]])
        self.assertNotIn("Form 8889", manifest["not_printed"])
