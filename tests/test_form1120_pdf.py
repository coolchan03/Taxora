"""Form 1120 official-PDF set tests using the pinned templates when present."""
import io
import unittest

from pypdf import PdfReader

from test_form1120_return import scenario1
from taxora.form1120_pdf import build_1120_pdf, default_template_dir, form_values
from taxora.form1120_return import build
from taxora.print_set import PrintSetError
from taxora.field_map_generated import pdf_sha256

TEMPLATES = default_template_dir()


class ValueTests(unittest.TestCase):
    def test_page1_and_schedule_j_values_cover_mapped_lines(self):
        result = build(scenario1())
        values = form_values(result, scenario1())
        p1 = values["1120"]
        self.assertEqual(p1[(1, "1a")], "684525.00")
        self.assertEqual(p1[(1, "31")], f"{result['page1']['31']:.2f}")
        self.assertEqual(p1[(3, "12")], f"{result['schedule_j']['12']:.2f}")
        self.assertIn((6, "L15.d"), p1)

    def test_unknown_attachment_conflicts_with_primary(self):
        with self.assertRaises(PrintSetError):
            build_1120_pdf(scenario1(), TEMPLATES or "/nonexistent", attachments={"1120": {(1, "1a"): "1.00"}})


@unittest.skipUnless(TEMPLATES, "needs the pinned 2025 Form 1120 template")
class BuildTests(unittest.TestCase):
    def test_1120_pdf_set_and_attachment_order(self):
        result, pdf, manifest = build_1120_pdf(
            scenario1(), TEMPLATES, attachments={"8990": {(1, "7"): "0.00"}}, copy="client")
        forms = [entry["form"] for entry in manifest["forms"]]
        self.assertEqual(forms, ["1120", "8990"])
        self.assertEqual(manifest["forms"][0]["template_sha256"], pdf_sha256("1120", 2025))
        self.assertTrue(pdf.startswith(b"%PDF"))
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 6 + len(PdfReader(TEMPLATES / "f8990--2025.pdf").pages))

    def test_missing_required_attachment_refused(self):
        with self.assertRaises(PrintSetError):
            build_1120_pdf(scenario1(), TEMPLATES, required_attachments=["8990"])


if __name__ == "__main__":
    unittest.main()
