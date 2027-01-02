import logging
import os
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from taxora.individual_payroll import WorkpaperError
from taxora.pdf_fill import fill_form

logging.getLogger("pypdf").setLevel(logging.ERROR)  # embedded-font notices from reading the official PDFs

CANDIDATES = [Path(p) for p in (os.environ.get("TAXORA_IRS_2025_DIR", ""), "references/federal/irs/2025",
                                "/home/user/src-2025/fm") if p]


def find(name):
    for d in CANDIDATES:
        if (d / name).is_file():
            return d / name
    return None


@unittest.skipUnless(find("f1040--2025.pdf"), "official Form 1040 PDF is not in the reference folder")
class PdfFillTests(unittest.TestCase):
    def setUp(self):
        self.pdf = find("f1040--2025.pdf")

    def text(self, data, page):
        return PdfReader(BytesIO(data)).pages[page - 1].extract_text()

    def test_fills_reviewed_lines_and_prints_them(self):
        out = fill_form("1040", 2025, self.pdf, {(1, "1a"): "52,000.00", (1, "9"): "61,500.00", (2, "37"): "1,234.00"})
        self.assertIn("52,000.00", self.text(out, 1))
        self.assertIn("61,500.00", self.text(out, 1))
        self.assertIn("1,234.00", self.text(out, 2))
        # flattened: no widgets remain on filled pages
        self.assertFalse([a for a in PdfReader(BytesIO(out)).pages[0].get("/Annots", []) or []
                          if a.get_object().get("/Subtype") == "/Widget"])

    def test_values_land_in_the_right_line(self):
        out = fill_form("1040", 2025, self.pdf, {(1, "1a"): "7777.11"})
        reader = PdfReader(BytesIO(out))
        words = [(w) for w in reader.pages[0].extract_text().splitlines() if "7777.11" in w]
        self.assertTrue(words)
        self.assertNotIn("7777.11", reader.pages[1].extract_text())

    def test_refusals(self):
        for values in ({(1, "20"): "1"}, {(1, "1a"): 5}, {(2, "3"): "1"}, {(9, "1a"): "1"}):
            with self.assertRaises(WorkpaperError):
                fill_form("1040", 2025, self.pdf, values)

    def test_wrong_template_refused(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf") as t:
            t.write(b"%PDF-1.4 not the form")
            t.flush()
            with self.assertRaises(WorkpaperError):
                fill_form("1040", 2025, t.name, {(1, "1a"): "1"})
        with self.assertRaises(WorkpaperError):
            fill_form("1040", 2025, "/nonexistent/f1040--2025.pdf", {(1, "1a"): "1"})

    def test_unreviewed_page_needs_opt_in(self):
        with self.assertRaisesRegex(WorkpaperError, "not visually checked"):
            fill_form("4972", 2025, find("f4972--2025.pdf") or self.pdf, {(3, "w1"): "5"})


    def test_duplicate_leaf_names_are_filled_independently(self):
        # Form 8825 has two fields named f1_99[0] (under Line14 and Line19). Filling by leaf name wrote line 19 into line 14 as well.
        template = find("f8825--2025.pdf")
        if not template:
            self.skipTest("official Form 8825 not available")
        import pypdf
        out = fill_form("8825", 2025, template, {(1, "14"): "111", (1, "19"): "999"}, allow_unreviewed=True)
        text = "".join(p.extract_text() or "" for p in pypdf.PdfReader(BytesIO(out)).pages)
        self.assertIn("111", text)
        self.assertIn("999", text)
        self.assertEqual(text.count("999"), 1)


class CheckBoxTests(unittest.TestCase):
    def test_check_box_values(self):
        from pathlib import Path as P
        import os
        pdf = P(os.environ.get("TAXORA_FM_DIR", "/home/user/src-2025/fm")) / "f8949--2025.pdf"
        if not pdf.exists():
            self.skipTest("pinned 8949 PDF not present")
        out = fill_form("8949", 2025, pdf, {(1, "box.A"): "X", (1, "box.B"): "", (1, "r1.d"): "10.00"})
        self.assertTrue(out.startswith(b"%PDF"))
        with self.assertRaises(WorkpaperError):
            fill_form("8949", 2025, pdf, {(1, "box.A"): "yes"})


if __name__ == "__main__":
    unittest.main()


def test_ruled_rows_are_drawn_one_line_to_a_row():
    import unittest
    from taxora.form1040_pdf import default_template_dir
    from taxora.pdf_fill import Rows, fill_form
    from io import BytesIO
    from pypdf import PdfReader
    folder = default_template_dir(year=2026)
    path = folder and folder / "f2441--2026.pdf"
    if not path or not path.is_file():
        raise unittest.SkipTest("official 2026 PDFs not downloaded")
    found = {}
    pdf = fill_form("2441", 2026, path, {(1, "1b.1"): Rows("9 Oak St\n\n\nAustin\nTX\n78701")})
    PdfReader(BytesIO(pdf)).pages[0].extract_text(visitor_text=lambda text, _cm, tm, _f, _s: found.update({text.strip(): tm[5]}))
    # The box is 72 points tall with six printed rows of 12.
    assert abs(found["Austin"] - found["TX"] - 12) < 0.1 and abs(found["9 Oak St"] - found["78701"] - 60) < 0.1
