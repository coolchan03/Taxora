"""Form 1065 return filled on the pinned official 2025 IRS PDFs."""
import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader

from taxora.form1065_pdf import FORM, K1_FORM, k1_fields, return_pdf, review_pdf
from taxora.individual_payroll import WorkpaperError, digest
from tests.test_form1065_return import k1_parts, return_input

HAVE_FORMS = FORM.is_file() and K1_FORM.is_file()


def text(pdf):
    return [re.sub(r"\s+", " ", page.extract_text()) for page in PdfReader(io.BytesIO(pdf)).pages]


@unittest.skipUnless(HAVE_FORMS, "The official 2025 Form 1065 and Schedule K-1 PDFs are not in the reference folder.")
class FilledReturn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        q = return_input()
        q["k1_parts"] = k1_parts()
        cls.result, cls.pdf = return_pdf(q)
        cls.pages = text(cls.pdf)

    def test_pages(self):
        # Form 1065 pages 1, 5, 6, then one K-1 for each of the two partners; no form fields left.
        reader = PdfReader(io.BytesIO(self.pdf))
        self.assertEqual(len(reader.pages), 5)
        self.assertFalse(any(p.get("/Annots") and any(a.get_object().get("/FT") for a in p["/Annots"])
                             for p in reader.pages))

    def test_page_1(self):
        page = self.pages[0]
        self.assertIn("DRAFT - NOT FOR FILING - Example Partners LLC", page)
        self.assertIn("1 Main St", page)
        for amount in ("150000.00", "40000.00", "30000.00", "70000.00", "80000.00", "541600", "00-0000001"):
            self.assertIn(amount, page)

    def test_schedule_k_and_balance_sheet(self):
        self.assertRegex(self.pages[1], r"Ordinary business income \(loss\) \(page 1, line 23\).*80000\.00")
        self.assertRegex(self.pages[1], r"Distributions of cash and marketable securities.*50000\.00")
        self.assertRegex(self.pages[1], r"Investment income.*1000\.00")
        page6 = self.pages[2]
        self.assertIn("81000.00", page6)  # analysis line 1, M-1 lines 1, 5 and 9, M-2 line 3
        self.assertIn("101000.00", page6)  # M-2 line 5
        self.assertIn("51000.00", page6)  # Schedule L line 14(d), M-2 line 9

    def test_k1s(self):
        for page in self.pages[3:]:
            self.assertIn("40000.00", page)
            self.assertIn("25500.00", page)  # item L ending capital
            self.assertIn("DRAFT - NOT FOR FILING", page)
        self.assertIn("Individual", self.pages[3])  # item I1
        self.assertIn("Example Partners LLC, 1 Main St", self.pages[3])  # item B
        self.assertIn("000-00-0001", self.pages[3])
        self.assertIn("000-00-0002", self.pages[4])

    def test_cli_writes_the_pdf(self):
        from taxora.__main__ import main
        q = return_input()
        with tempfile.TemporaryDirectory() as d:
            src, dest = Path(d) / "return.json", Path(d) / "return.pdf"
            src.write_text(json.dumps(q))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--form1065-pdf", str(src), str(dest), "--review-digest", digest(q)]), 0)
            self.assertTrue(dest.read_bytes().startswith(b"%PDF"))
            self.assertIn("not for filing", out.getvalue())
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(main(["--form1065-pdf", str(src), str(Path(d) / "x.pdf"),
                                          "--review-digest", "0" * 64]), 0)


class Fields(unittest.TestCase):
    def test_coded_boxes_overflow_to_statement(self):
        from taxora.form1065_print import PrintRow, PrintSet
        rows = tuple(PrintRow(line=f"19{c}", caption="", amount=__import__("decimal").Decimal("1"),
                              field_id=None, attachments=()) for c in "ADF")
        fields = k1_fields(PrintSet(form="Schedule K-1 (Form 1065)", rows=rows, attachments=()))
        self.assertEqual((fields["Line19[0]"], fields["f1_89[0]"]), ("A", "1.00"))
        self.assertEqual((fields["f1_90[0]"], fields["f1_91[0]"]), ("*", "STMT"))

    def test_wrong_template_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "f1065.pdf"
            bad.write_bytes(b"%PDF-1.7 not the form")
            with self.assertRaisesRegex(WorkpaperError, "pinned"):
                review_pdf({}, template=bad)


if __name__ == "__main__":
    unittest.main()
