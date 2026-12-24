"""Form 1125-A and Form 1125-E field maps, PDF fill and 1120/1120-S attachment tests."""
import copy
import io
import unittest
from decimal import Decimal

from pypdf import PdfReader

from taxora.form1120_pdf import build_1120_pdf, default_template_dir as dir_1120, required_from_inputs as req_1120
from taxora.form1120s_pdf import (build_1120s_pdf, default_template_dir as dir_1120s,
                                  form_values as form_values_1120s, required_from_inputs as req_1120s)
from taxora.form1125a import cost_of_goods_sold
from taxora.form1125a_pdf import form_values as cogs_values
from taxora.form1125e import compute as officers_compute
from taxora.form1125e_pdf import form_values as officers_values
from taxora.field_map_generated import mapped_lines, pdf_sha256
from taxora.individual_payroll import WorkpaperError
from taxora.pdf_fill import fill_form
from taxora.print_set import PrintSetError
from test_form1120_return import scenario1
from test_form1120s_return import ats5

TEMPLATES = dir_1120()
COGS = dict(line1="10000.00", line2="40000.00", line3="12000.00", line4="2000.00", line5="3000.00", line7="15000.00")
OFFICERS = {"officers": [
    {"name": "Pat Officer", "ssn": "***-**-1234", "percent_time": "100", "percent_common": "50",
     "percent_preferred": "10.5", "compensation": "250000.00"},
    {"name": "Sam Officer", "ssn": "***-**-5678", "percent_time": "50", "percent_common": "25",
     "percent_preferred": "0", "compensation": "100000.00"}],
    "claimed_elsewhere": "5000.00"}
HEADER = {"name": "Synthetic Client Inc.", "ein": "00-0000001"}
HAVE_TEMPLATES = bool(TEMPLATES) and all(
    (TEMPLATES / f"f{name}--2025.pdf").is_file() for name in ("1120", "1120s", "1120ssk", "1125a", "1125e", "4797", "4562"))


class ValueTests(unittest.TestCase):
    def test_maps_pin_the_official_pdfs_and_cover_every_widget(self):
        self.assertEqual(pdf_sha256("1125a", 2025), "447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2")
        self.assertEqual(pdf_sha256("1125e", 2025), "7d3295ba7039b4b0e84786f75f481dd1ca98df10c0695fade6fdaacc6817e729")
        lines_a = mapped_lines("1125a", 2025)
        for key in ("p1:name", "p1:ein", "p1:1", "p1:2", "p1:3", "p1:4", "p1:5", "p1:6", "p1:7", "p1:8",
                    "p1:9a_i", "p1:9a_vi", "p1:9a_other", "p1:9b", "p1:9c", "p1:9d_i", "p1:9d_ii",
                    "p1:9e_yes", "p1:9e_no", "p1:9f_yes", "p1:9f_no"):
            self.assertIn(key, lines_a)
        lines_e = mapped_lines("1125e", 2025)
        for row in range(1, 21):
            for col in "abcdef":
                self.assertIn(f"p1:r{row}.{col}", lines_e)
        self.assertIn("p1:2", lines_e)
        self.assertIn("p1:4", lines_e)

    def test_2024_1125_maps_are_the_same_pdf_as_the_2025_maps(self):
        for key in ("1125a", "1125e"):
            self.assertEqual(pdf_sha256(key, 2024), pdf_sha256(key, 2025))
            self.assertEqual(set(mapped_lines(key, 2024)), set(mapped_lines(key, 2025)))

    def test_cogs_values_reconcile_lines_and_header(self):
        values = cogs_values(cost_of_goods_sold(**COGS), COGS, header=HEADER)
        self.assertEqual(values[(1, "6")], "67000.00")
        self.assertEqual(values[(1, "8")], "52000.00")
        self.assertEqual(values[(1, "name")], "Synthetic Client Inc.")
        self.assertEqual(values[(1, "ein")], "00-0000001")
        self.assertNotIn((1, "9e_yes"), values)

    def test_cogs_line9_reviewed_check_boxes_and_text(self):
        values = cogs_values(cost_of_goods_sold(**COGS), COGS,
                             valuation={"9a_i": True, "9a_other": "Weighted average", "9b": False,
                                        "9c": True, "9d_i": "12000.00", "9e_no": True, "9f_yes": True})
        self.assertEqual(values[(1, "9a_i")], "X")
        self.assertNotIn((1, "9b"), values)
        self.assertEqual(values[(1, "9c")], "X")
        self.assertEqual(values[(1, "9a_other")], "Weighted average")
        self.assertEqual(values[(1, "9d_i")], "12000.00")
        self.assertEqual(values[(1, "9e_no")], "X")
        self.assertEqual(values[(1, "9f_yes")], "X")

    def test_cogs_refuses_tampered_result_and_yes_no_conflict(self):
        result = cost_of_goods_sold(**COGS)
        with self.assertRaisesRegex(WorkpaperError, "line 8"):
            cogs_values(dict(result, **{"8": Decimal("1.00")}), COGS)
        with self.assertRaisesRegex(WorkpaperError, "line 6"):
            cogs_values(dict(result, **{"6": Decimal("1.00")}), COGS)
        with self.assertRaisesRegex(WorkpaperError, "Yes and No"):
            cogs_values(result, COGS, valuation={"9e_yes": True, "9e_no": True})
        with self.assertRaisesRegex(WorkpaperError, "no reviewed key"):
            cogs_values(result, COGS, valuation={"9z": True})
        with self.assertRaisesRegex(WorkpaperError, "line 3"):
            cogs_values(result, dict(COGS, line3="-1"), header=HEADER)

    def test_officer_values_reconcile_rows_and_lines(self):
        result = officers_compute(OFFICERS)
        values = officers_values(result, header=HEADER)
        self.assertEqual(values[(1, "r1.a")], "Pat Officer")
        self.assertEqual(values[(1, "r1.c")], "100")
        self.assertEqual(values[(1, "r1.e")], "10.5")
        self.assertEqual(values[(1, "r1.f")], "250000.00")
        self.assertEqual(values[(1, "r2.b")], "***-**-5678")
        self.assertEqual(values[(1, "2")], "350000.00")
        self.assertEqual(values[(1, "3")], "5000.00")
        self.assertEqual(values[(1, "4")], "345000.00")
        self.assertEqual(values[(1, "ein")], "00-0000001")

    def test_officer_more_than_20_rows_or_tampered_total_refused(self):
        rows = [{"name": f"Officer {i}", "ssn": "000-00-0001", "percent_time": "10",
                 "percent_common": "1", "percent_preferred": "0", "compensation": "100.00"}
                for i in range(21)]
        with self.assertRaisesRegex(WorkpaperError, "20 officer rows"):
            officers_values(officers_compute({"officers": rows, "claimed_elsewhere": "0"}))
        result = officers_compute(OFFICERS)
        with self.assertRaisesRegex(WorkpaperError, "line 2"):
            officers_values(dict(result, **{"2": Decimal("1.00")}))
        with self.assertRaisesRegex(WorkpaperError, "line 4"):
            officers_values(dict(result, **{"4": Decimal("1.00")}))

    def test_required_attachments_derived_from_1125_sources(self):
        q = scenario1()
        q["sources"] = {"form_1125a": dict(COGS), "form_1125e": OFFICERS}
        required = req_1120(q, {"sources": {"form_1125a": {"6": "1", "8": "1"},
                                            "form_1125e": {"4": "1"}}})
        self.assertIn("1125a", required)
        self.assertIn("1125e", required)
        required_s = req_1120s({"page1": {}}, {"sources": {"form_1125a": {}, "form_1125e": {}}})
        self.assertIn("1125a", required_s)
        self.assertIn("1125e", required_s)


class Attachment2024(unittest.TestCase):
    """2024 1125-A/1125-E attachment refusal: the 2024 map is installed, the 2024 template file is not."""

    def test_required_attachments_name_the_missing_2024_template(self):
        for key, name in (("form_1125a", "1125a"), ("form_1125e", "1125e")):
            with self.assertRaises(PrintSetError) as caught:
                req_1120s({"page1": {}}, {"sources": {key: {}}}, tax_year=2024)
            message = str(caught.exception)
            self.assertIn(f"f{name}--2024.pdf", message)
            self.assertIn(f"f{name}--2025.pdf", message)
            self.assertIn("verified 2024 field map is installed", message)

    def test_1120s_values_refuse_2024_attachment_with_the_template_reason(self):
        from taxora.form1120s_return import build
        with self.assertRaises(PrintSetError) as caught:
            form_values_1120s(build(ats5()), ats5(), year=2024)
        self.assertIn("f1125a--2024.pdf", str(caught.exception))


@unittest.skipUnless(HAVE_TEMPLATES, "needs pinned 2025 templates including 1125a and 1125e")
class PdfTests(unittest.TestCase):
    def test_official_1125a_pdf_fill_flattens_and_keeps_all_pages(self):
        values = cogs_values(cost_of_goods_sold(**COGS), COGS, header=HEADER,
                             valuation={"9a_i": True, "9a_other": "Weighted average", "9e_no": True,
                                        "9f_yes": True, "9d_i": "12000.00"})
        pdf = fill_form("1125a", 2025, TEMPLATES / "f1125a--2025.pdf", values)
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 3)
        text = (reader.pages[0].extract_text() or "").replace(",", "")
        for expected in ("Synthetic Client Inc.", "00-0000001", "10000.00", "40000.00", "12000.00",
                         "67000.00", "15000.00", "52000.00", "Weighted average"):
            self.assertIn(expected, text)

    def test_2024_map_fills_the_pinned_same_pdf_template(self):
        # The 2024 maps pin the same PDF as the 2025 templates, so the 2024 map fills it.
        values = cogs_values(cost_of_goods_sold(**COGS), COGS, header=HEADER)
        pdf = fill_form("1125a", 2024, TEMPLATES / "f1125a--2025.pdf", values)
        text = (PdfReader(io.BytesIO(pdf)).pages[0].extract_text() or "").replace(",", "")
        self.assertIn("67000.00", text)
        self.assertIn("Synthetic Client Inc.", text)
        values = officers_values(officers_compute(OFFICERS), header=HEADER)
        pdf = fill_form("1125e", 2024, TEMPLATES / "f1125e--2025.pdf", values)
        text = (PdfReader(io.BytesIO(pdf)).pages[0].extract_text() or "").replace(",", "")
        self.assertIn("Pat Officer", text)
        self.assertIn("345000.00", text)

    def test_official_1125e_pdf_fill_flattens_and_keeps_rows(self):
        values = officers_values(officers_compute(OFFICERS), header=HEADER)
        pdf = fill_form("1125e", 2025, TEMPLATES / "f1125e--2025.pdf", values)
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 1)
        text = (reader.pages[0].extract_text() or "").replace(",", "")
        for expected in ("Synthetic Client Inc.", "Pat Officer", "Sam Officer", "***-**-1234",
                         "250000.00", "100000.00", "350000.00", "5000.00", "345000.00"):
            self.assertIn(expected, text)

    def test_1120_pdf_set_prepares_and_attaches_1125a_and_1125e(self):
        q = copy.deepcopy(scenario1())
        del q["page1"]["cost_of_goods_sold"]
        del q["page1"]["officer_compensation"]
        q["sources"] = {
            "form_1125a": {"line1": "0", "line2": "419245", "line3": "0", "line4": "0", "line5": "0",
                           "line7": "200000"},
            "form_1125e": {"officers": [{"name": "Pat Officer", "ssn": "***-**-1234", "percent_time": "100",
                                         "percent_common": "100", "percent_preferred": "0",
                                         "compensation": "1000000"}], "claimed_elsewhere": "0"}}
        result, pdf, manifest = build_1120_pdf(q, TEMPLATES)
        self.assertEqual(result["page1"]["2"], Decimal("219245.00"))
        self.assertEqual(result["page1"]["12"], Decimal("1000000.00"))
        self.assertEqual([entry["form"] for entry in manifest["forms"]],
                         ["1120", "1120sm3", "1125a", "1125e"])
        self.assertEqual(manifest["required_forms"], ["1120sm3", "1125a", "1125e"])
        self.assertEqual(manifest["pages"], 6 + 3 + 3 + 1)
        self.assertEqual(manifest["forms"][2]["template_sha256"], pdf_sha256("1125a", 2025))
        self.assertEqual(manifest["forms"][3]["template_sha256"], pdf_sha256("1125e", 2025))
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_1120s_pdf_set_prepares_and_attaches_1125a_and_1125e(self):
        q = ats5()
        result, pdf, manifest = build_1120s_pdf(
            q, dir_1120s(), attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}})
        forms = [entry["form"] for entry in manifest["forms"]]
        self.assertEqual(forms, ["1120s", "4797", "4562", "1120ssk", "1120ssk", "1125a", "1125e"])
        self.assertEqual(manifest["required_forms"], ["1125a", "1125e", "4797"])
        entries = {entry["form"]: entry for entry in manifest["forms"]}
        self.assertEqual(entries["1125a"]["template_sha256"], pdf_sha256("1125a", 2025))
        self.assertEqual(entries["1125e"]["template_sha256"], pdf_sha256("1125e", 2025))
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(manifest["pages"], len(reader.pages))


if __name__ == "__main__":
    unittest.main()
