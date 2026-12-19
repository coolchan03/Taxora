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
        self.assertEqual(forms, ["1120s", "4797", "4562", "1120ssk", "1120ssk"])
        self.assertEqual(manifest["required_forms"], ["4797"])
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1120s", 2025))
        self.assertEqual(manifest["forms"][-1]["template_sha256"], pdf_sha256("1120ssk", 2025))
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


if __name__ == "__main__":
    unittest.main()
