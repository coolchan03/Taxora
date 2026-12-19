"""Form 1120-S official-PDF set tests using the pinned templates when present."""
import io
import unittest
from pathlib import Path

from pypdf import PdfReader

from test_form1120s_return import ats5
from taxora.form1120s_pdf import build_1120s_pdf, default_template_dir, required_from_inputs
from taxora.print_set import PrintSetError, build_return_set
from taxora.field_map_generated import pdf_sha256

TEMPLATES = default_template_dir()


class RequiredTests(unittest.TestCase):
    def test_build_return_set_refuses_missing_required_attachment(self):
        with self.assertRaises(PrintSetError):
            build_return_set("1120s", {"1120s": {(1, "22"): "1.00"}}, "/nonexistent", required=["4797"])

    def test_bad_required_type_is_refused(self):
        with self.assertRaises(PrintSetError):
            build_return_set("1120s", {"1120s": {(1, "22"): "1.00"}}, "/nonexistent", required="4797")

    def test_required_derived_from_entered_return(self):
        q = ats5()
        required = required_from_inputs(q, {"sources": {"form_4562": {"12": "0.00"}}})
        self.assertIn("4797", required)
        self.assertIn("4562", required)


@unittest.skipUnless(TEMPLATES, "needs pinned 2025 1120-S and K-1 templates")
class BuildTests(unittest.TestCase):
    def test_full_1120s_set_fills_page1_k_k1_and_orders_attachments(self):
        result, pdf, manifest = build_1120s_pdf(
            ats5(), TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}},
            copy="client")
        forms = [entry["form"] for entry in manifest["forms"]]
        self.assertEqual(forms, ["1120s", "4797", "4562", "1120ssk", "1120ssk", "1125a", "1125e"])
        self.assertEqual(manifest["required_forms"], ["1125a", "1125e", "4797"])
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1120s", 2025))
        self.assertTrue(all(entry["template_sha256"] == pdf_sha256("1120ssk", 2025)
                            for entry in manifest["forms"] if entry["form"] == "1120ssk"))
        reader = PdfReader(io.BytesIO(pdf))
        self.assertGreater(len(reader.pages), 5)
        # pdf_fill flattens widgets, so check the filled page 1 text with the return's values.
        page1_text = reader.pages[0].extract_text() or ""
        self.assertIn("1124560", page1_text.replace(",", "").replace(" ", ""))

    def test_missing_required_attachment_is_refused(self):
        with self.assertRaises(PrintSetError):
            build_1120s_pdf(ats5(), TEMPLATES, required_attachments=["4797"])

    def test_unknown_attachment_conflicts_with_primary(self):
        with self.assertRaises(PrintSetError):
            build_1120s_pdf(ats5(), TEMPLATES, attachments={"1120s": {(1, "22"): "1.00"}})

    def test_k1_count_matches_shareholders(self):
        result, pdf, manifest = build_1120s_pdf(
            ats5(), TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}})
        k1_entries = [entry for entry in manifest["forms"] if entry["form"] == "1120ssk"]
        self.assertEqual(len(k1_entries), len(result["k1s"]))
        self.assertEqual([entry["instance"] for entry in k1_entries], [1, 2])


class ScheduleM1M2KeyTests(unittest.TestCase):
    """Page 5 Schedule M-1/M-2 verified field keys (no PDF template needed)."""

    def test_verified_keys_point_to_printed_widgets(self):
        from taxora import field_map_generated as maps
        prefix = "topmostSubform[0].Page5[0]."
        expected = {
            ("M1.1", "SchM-1_Left[0].f5_1[0]"), ("M1.2", "SchM-1_Left[0].f5_4[0]"),
            ("M1.3", "SchM-1_Left[0].f5_9[0]"), ("M1.3a", "SchM-1_Left[0].f5_5[0]"),
            ("M1.3b", "SchM-1_Left[0].f5_7[0]"), ("M1.4", "SchM-1_Left[0].f5_10[0]"),
            ("M1.5", "SchM-1_Right[0].f5_13[0]"), ("M1.5a", "SchM-1_Right[0].f5_11[0]"),
            ("M1.6", "SchM-1_Right[0].f5_16[0]"), ("M1.6a", "SchM-1_Right[0].f5_14[0]"),
            ("M1.7", "SchM-1_Right[0].f5_17[0]"), ("M1.8", "SchM-1_Right[0].f5_18[0]"),
        }
        for line, widget in expected:
            self.assertEqual(maps.field_for("1120s", 2025, 5, line), prefix + widget)
        n = 19
        for line in range(1, 9):
            for ci, col in enumerate("abcd"):
                widget = f"Table_SchM-2[0].Line{line}[0].f5_{n + 4 * (line - 1) + ci}[0]"
                self.assertEqual(maps.field_for("1120s", 2025, 5, f"M2.{col}.{line}"), prefix + widget)

    def test_values_from_built_return(self):
        from taxora.form1120s_pdf import schedule_m1_values, schedule_m2_values
        q = ats5()
        from taxora.form1120s_return import build
        result = build(q)
        m1 = schedule_m1_values(result, q["schedule_m1"])
        self.assertEqual(m1[(5, "M1.1")], "89997.00")
        self.assertEqual(m1[(5, "M1.3")], "486.00")
        self.assertEqual(m1[(5, "M1.8")], "80032.00")
        self.assertEqual(m1[(5, "M1.3a")], "0.00")
        self.assertEqual(m1[(5, "M1.3b")], "486.00")
        # Aggregate line 3 input without printed detail rows leaves them blank.
        aggregate = dict(q["schedule_m1"])
        aggregate.pop("depreciation_books_not_k")
        aggregate.pop("travel_entertainment_books_not_k")
        aggregate["expenses_books_not_k"] = "486"
        self.assertNotIn((5, "M1.3a"), schedule_m1_values(result, aggregate))
        m2 = schedule_m2_values(result)
        self.assertEqual(m2[(5, "M2.a.1")], "30238.00")
        self.assertEqual(m2[(5, "M2.a.8")], "76597.00")
        self.assertEqual(m2[(5, "M2.d.3")], "486.00")
        self.assertEqual(m2[(5, "M2.d.8")], "486.00")
        self.assertEqual(len([k for k in m2 if k[1].startswith("M2.")]), 32)


@unittest.skipUnless(TEMPLATES, "needs pinned 2025 1120-S and K-1 templates")
class ScheduleM1M2PdfTests(unittest.TestCase):
    def test_filled_pdf_page5_carries_m1_and_m2_amounts(self):
        result, pdf, manifest = build_1120s_pdf(
            ats5(), TEMPLATES,
            attachments={"4562": {(1, "17"): "11463.00"}, "4797": {(1, "17"): "5179.00"}})
        reader = PdfReader(io.BytesIO(pdf))
        text = (reader.pages[4].extract_text() or "").replace(",", "")
        for value in ("89997.00", "93368.00", "80032.00", "30238.00", "87920.00",
                      "76597.00", "486.00"):
            self.assertIn(value, text)
        self.assertEqual(reader.pages[4].get("/Annots"), None)  # flattened, not interactive


if __name__ == "__main__":
    unittest.main()
