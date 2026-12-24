"""The 2025 unverified-revision warning machinery appears on the printed set.

Since 2026-12-24 no form is listed as unverified for 2025 (the continuous-use revisions of Forms 8867,
5472, 8858 and 8938 were identified; see taxora/unsupported_forms.py), so these tests put sample entries
in UNVERIFIED_2025 while they run.

The warning is a cover page placed first in the set; no official IRS page is altered. The integration
test needs the pinned 2025 templates in references/federal/irs/2025 and is skipped when they are absent.
"""
import os
import unittest
from unittest import mock
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from taxora.print_set import build_print_set, unverified_forms_on_return, warning_page
from taxora import unsupported_forms
from taxora.unsupported_forms import HEADER_WARNING

SAMPLE = {"8867": "Form 8867 (sample): 2026 revision used for 2025",
          "8858": "Form 8858 (sample): 2026 revision used for 2025",
          "8938": "Form 8938 (sample): 2026 revision used for 2025"}

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = Path(os.environ.get("TAXORA_IRS_2025_DIR", ROOT / "references" / "federal" / "irs" / "2025"))
HAVE = (TEMPLATES / "f1040--2025.pdf").is_file()


def _text(pdf_bytes):
    return "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(pdf_bytes)).pages)


@mock.patch.dict(unsupported_forms.UNVERIFIED_2025, SAMPLE)
class WarningPageTests(unittest.TestCase):
    def test_cover_page_carries_the_warning_and_form_names(self):
        page = warning_page(["8938", "8867"])
        writer_text = page.extract_text()
        self.assertIn(HEADER_WARNING, writer_text)
        self.assertIn("Form 8867", writer_text)
        self.assertIn("Form 8938", writer_text)

    def test_only_2025_unverified_forms_are_flagged(self):
        self.assertEqual(unverified_forms_on_return([{"form": "8867"}, "1040", "8858"]), ["8858", "8867"])
        self.assertEqual(unverified_forms_on_return(["5472"], year=2024), [])
        self.assertEqual(unverified_forms_on_return([]), [])

    def test_nothing_is_flagged_without_an_unverified_entry(self):
        with mock.patch.dict(unsupported_forms.UNVERIFIED_2025, {}, clear=True):
            self.assertEqual(unverified_forms_on_return(["8867", "5472", "8858", "8938"]), [])


@unittest.skipUnless(HAVE, "pinned 2025 templates absent from references/federal/irs/2025")
class ReturnSetWarningTests(unittest.TestCase):
    @mock.patch.dict(unsupported_forms.UNVERIFIED_2025, SAMPLE)
    def test_return_set_with_unverified_form_prints_the_warning(self):
        values = {"1040": {(1, "1a"): "50000.00"}, "1040sc": {(1, "1"): "9000.00"}}
        pdf, manifest = build_print_set("1040", values, TEMPLATES, unverified=[{"form": "8938", "where": "x"}])
        self.assertEqual(manifest["unverified_forms"], ["8938"])
        self.assertEqual(manifest["warning"], HEADER_WARNING)
        self.assertIn(HEADER_WARNING, _text(pdf))
        self.assertEqual(manifest["forms"][0]["first_page"], 2)
        self.assertEqual(manifest["pages"], manifest["forms"][-1]["last_page"])

    def test_return_set_without_unverified_form_has_no_warning(self):
        pdf, manifest = build_print_set("1040", {"1040": {(1, "1a"): "50000.00"}}, TEMPLATES)
        self.assertNotIn("unverified_forms", manifest)
        self.assertNotIn(HEADER_WARNING, _text(pdf))


if __name__ == "__main__":
    unittest.main()
