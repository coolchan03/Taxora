"""Labeled text review copies for no-fillable niche forms."""
import unittest

from pypdf import PdfReader

from taxora.form8986 import form8985, statements
from taxora.individual_payroll import digest
from taxora.print_set import text_page
from taxora.review_copy_pdf import (
    NOT_OFFICIAL,
    form8985_review_pdf,
    form8986_review_pdf,
    form990sr_review_pdf,
    review_copy_pdf,
)


class ReviewCopyTests(unittest.TestCase):
    def test_generic_pdf_is_labeled_and_paginates(self):
        pdf = review_copy_pdf("Form 8985", [f"line {i}" for i in range(45)])
        reader = PdfReader(__import__("io").BytesIO(pdf))
        self.assertEqual(len(reader.pages), 2)
        text = reader.pages[0].extract_text()
        self.assertIn(NOT_OFFICIAL, text)
        self.assertIn("line 0", text)

    def test_8986_and_8985_copies_use_engine_result(self):
        q = {"push_out": "section_6226_election", "reviewed_year_end": "2022-12-31",
             "adjustment_year_begins": "2025-01-01", "adjustment_year_end": "2025-12-31",
             "final_determination_date": "2025-10-01", "furnished_date": "2025-11-20",
             "adjustments": [{"line": "1", "title": "Ordinary business income (loss)", "code": None,
                              "total_adjustment": "1000.00"}],
             "partners": [{"partner_id": "A", "lines": [
                 {"line": "1", "code": None, "as_reported": "0.00", "approved_modification": "0.00",
                  "share_of_adjustment": "1000.00"}]}],
             "source_id": "ws-8986", "reviewed": True}
        result = statements(q, digest(q))
        pdf86 = form8986_review_pdf(result)
        text86 = "\n".join(page.extract_text() for page in PdfReader(__import__("io").BytesIO(pdf86)).pages)
        self.assertIn(NOT_OFFICIAL, text86)
        self.assertIn("Partner: A", text86)
        pdf85 = form8985_review_pdf(form8985(result))
        text85 = "\n".join(page.extract_text() for page in PdfReader(__import__("io").BytesIO(pdf85)).pages)
        self.assertIn("number_of_forms_8986: 1", text85)

    def test_990_schedule_r_copy(self):
        pdf = form990sr_review_pdf({"part1": [{"name": "Org", "code": "A"}]})
        text = "\n".join(page.extract_text() for page in PdfReader(__import__("io").BytesIO(pdf)).pages)
        self.assertIn(NOT_OFFICIAL, text)
        self.assertIn("Org", text)


if __name__ == "__main__":
    unittest.main()
