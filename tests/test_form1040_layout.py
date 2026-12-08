"""DRAFT overlay of printed Form 1040 (2025) amounts onto the official 2025 PDF (page 1).

Each filled value must land in the amount box on the same row as its printed label. The check
reads the label's own text position and the widget rectangle from the output PDF. The 2025
form comes from references/ (not committed here); the test skips with a reason if it is absent.
"""
import io
import os
import unittest

try:
    import pypdf
except ImportError:  # pragma: no cover
    pypdf = None

from taxora import form1040_layout as L
from taxora.diagnostics import DiagnosticError

PDF = "P:/AI Projects/Taxora/references/federal/irs/2025/f1040--2025.pdf"
VALUES = {"1z": "48736.23", "9": "58260.89", "11a": "57985.65", "1a": "0", "2b": "67.21"}


def _source():
    if os.path.exists(PDF):
        with open(PDF, "rb") as fh:
            return fh.read()
    return None


@unittest.skipIf(pypdf is None, "pypdf is not installed")
class Form1040LayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = _source()

    def setUp(self):
        if self.data is None:
            self.skipTest("f1040--2025.pdf is not in references/ for this checkout")

    def test_each_printed_line_maps_to_one_box_on_its_row(self):
        places = L.placements(pypdf.PdfReader(io.BytesIO(self.data)).pages[0])
        for line in VALUES:
            self.assertIn(line, places)
            name, rect, label_y = places[line]
            self.assertLessEqual(rect[1], label_y)
            self.assertLessEqual(label_y, rect[3])

    def test_filled_values_land_in_their_boxes(self):
        out = L.fill_draft(self.data, VALUES)
        reader = pypdf.PdfReader(io.BytesIO(out))
        places = L.placements(reader.pages[0])
        fields = reader.get_fields()
        for line, value in VALUES.items():
            name, rect, label_y = places[line]
            matches = [v for k, v in fields.items() if k == name or k.endswith("." + name)]
            self.assertEqual(len(matches), 1, name)
            self.assertEqual(str(matches[0].get("/V")), L.amount(L.money(value)))
            self.assertTrue(rect[1] <= label_y <= rect[3])

    def test_draft_banner_is_on_page_one(self):
        out = L.fill_draft(self.data, VALUES)
        page = pypdf.PdfReader(io.BytesIO(out)).pages[0]
        texts = [a.get_object().get("/Contents") for a in page.get("/Annots", [])]
        self.assertIn(L.DRAFT_TEXT, texts)

    def test_unmapped_line_is_refused(self):
        with self.assertRaises(L.LayoutError):
            L.fill_draft(self.data, {"99": "1.00"})

    def test_layout_refusal_has_form_diagnostic(self):
        with self.assertRaises(DiagnosticError) as ctx:
            L.fill_draft(self.data, {"99": "1.00"})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040")
        self.assertEqual(ctx.exception.diagnostic.line, "99")


if __name__ == "__main__":
    unittest.main()
