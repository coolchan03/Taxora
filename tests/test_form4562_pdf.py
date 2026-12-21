"""Form 4562 official PDF fill: Part VI amortization, Part V Section C, and the 1120 set."""
import io
import json
import unittest
from hashlib import sha256
from pathlib import Path

from pypdf import PdfReader

from taxora import form4562_pdf
from taxora.field_map_generated import field_for, mapped_lines
from taxora.form4562_amortization import part_vi, section_c
from taxora.individual_payroll import WorkpaperError
from taxora.pdf_fill import fill_form
from taxora.print_set import PrintSetError
from taxora.form4562_pdf import (SECTION_C_KEYS, build_4562_pdf, default_template_dir,
                                 form_values, part_vi_values, section_c_values)

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = default_template_dir()
HAVE_TEMPLATE = bool(TEMPLATES) and (TEMPLATES / "f4562--2025.pdf").is_file()


def row(**kw):
    base = dict(description="Startup costs", date_amortization_begins="2025-07-01",
                amortizable_amount="18000.00", code_section="195", period_months=180, percentage=None)
    base.update(kw)
    return base


class MapTests(unittest.TestCase):
    def test_page3_part_vi_and_section_c_keys_are_verified(self):
        data = json.loads((ROOT / "data" / "pdf_field_maps" / "4562-2025.json").read_text())
        # The map pins the official 2025 Form 4562; page 3 holds Part VI and Section C.
        pin = data["sha256"]
        self.assertEqual(pin, "c05f9d1f5e26b1b21e18b0a13adbbcd3d568bb9f3ca53bd7bba7c795c7799b4a")
        self.assertEqual(data["review"]["pages"], [1, 2, 3])
        for key, name in (("p3:43", "f3_13[0]"), ("p3:44", "f3_14[0]")):
            self.assertEqual(field_for("4562", 2025, 3, key.split(":")[1]), f"topmostSubform[0].Page3[0].{name}")
        for number in range(1, 13):
            self.assertTrue(field_for("4562", 2025, 3, f"w{number}").startswith(
                "topmostSubform[0].Page3[0].PartVITable[0]."))
        # Section C: the left box (x=526.8) is Yes and the right box (x=555.6) is No.
        for question, (yes_key, no_key) in SECTION_C_KEYS.items():
            self.assertEqual(yes_key, f"cb{2 * (int(question) - 37) + 1}")
            self.assertEqual(no_key, f"cb{2 * (int(question) - 37) + 2}")
        for key, suffix in (("cb1", "c3_1[0]"), ("cb2", "c3_1[1]"), ("cb3", "c3_2[0]"), ("cb4", "c3_2[1]"),
                            ("cb5", "c3_3[0]"), ("cb6", "c3_3[1]"), ("cb7", "c3_4[0]"), ("cb8", "c3_4[1]"),
                            ("cb9", "c3_5[0]"), ("cb10", "c3_5[1]")):
            self.assertEqual(field_for("4562", 2025, 3, key), f"topmostSubform[0].Page3[0].{suffix}")
        # Stale refused entries for now-mapped page 3 fields were cleaned; only p2:23a/23b stay refused.
        self.assertEqual([r["line"] for r in data["refused"]], ["p2:23a", "p2:23b"])
        lines = set(mapped_lines("4562", 2025))
        self.assertTrue({f"p3:w{n}" for n in range(1, 13)} | {"p3:43", "p3:44"} <= lines)
        self.assertFalse([k for k in lines if k.startswith("p3:") and k[3:].startswith("cb")][10:])
        if (ROOT / "references" / "federal" / "irs" / "2025" / "f4562--2025.pdf").is_file():
            self.assertEqual(sha256((ROOT / "references" / "federal" / "irs" / "2025" /
                                     "f4562--2025.pdf").read_bytes()).hexdigest(), pin)

    def test_2024_has_no_part_vi_page3_map(self):
        self.assertFalse([k for k in mapped_lines("4562", 2024) if k.startswith("p3:")])


class ValueTests(unittest.TestCase):
    def test_two_printed_line42_rows_and_line43_total(self):
        r = part_vi(
            current_year=[row(),
                          row(description="Organization costs", date_amortization_begins="2025-03-01",
                              amortizable_amount="5000.00", code_section="248", percentage="0.10",
                              period_months=None)],
            prior_year=[row(description="Lease bonus", date_amortization_begins="2023-01-01",
                            amortizable_amount="12000.00", code_section="1", period_months=60)])
        self.assertEqual(r["line44"], "3500.00")
        values = part_vi_values(r)
        self.assertEqual(values, {
            (3, "w1"): "Startup costs", (3, "w2"): "2025-07-01", (3, "w3"): "18000.00",
            (3, "w4"): "195", (3, "w5"): "180 months", (3, "w6"): "600.00",
            (3, "w7"): "Organization costs", (3, "w8"): "2025-03-01", (3, "w9"): "5000.00",
            (3, "w10"): "248", (3, "w11"): "10%", (3, "w12"): "500.00",
            (3, "43"): "2400.00", (3, "44"): "3500.00",
        })

    def test_line42_only_leaves_the_line43_box_blank(self):
        values = part_vi_values(part_vi(current_year=[row()]))
        self.assertEqual(values[(3, "w1")], "Startup costs")
        self.assertEqual(values[(3, "w6")], "600.00")
        self.assertEqual(values[(3, "44")], "600.00")
        self.assertNotIn((3, "43"), values)

    def test_prior_year_rows_only_fill_the_line43_box_and_line44(self):
        r = part_vi(prior_year=[row(description="Intangible", date_amortization_begins="2016-01-01",
                                    amortizable_amount="12000.00", code_section="197", period_months=120)])
        self.assertEqual(part_vi_values(r), {(3, "43"): "1200.00", (3, "44"): "1200.00"})

    def test_empty_part_vi_prints_nothing(self):
        self.assertEqual(part_vi_values(part_vi()), {})
        self.assertEqual(form_values(part_vi=part_vi()), {})

    def test_three_line42_rows_are_refused_no_statement_page(self):
        r = part_vi(current_year=[row(), row(description="Second"), row(description="Third")])
        with self.assertRaisesRegex(WorkpaperError, "form prints two rows"):
            part_vi_values(r)

    def test_line44_must_equal_the_row_totals(self):
        r = part_vi(current_year=[row()])
        r["line44"] = "601.00"
        with self.assertRaisesRegex(WorkpaperError, "does not equal the column \\(f\\) totals"):
            part_vi_values(r)

    def test_bad_part_vi_inputs_are_refused(self):
        with self.assertRaisesRegex(WorkpaperError, "part_vi\\(\\) result"):
            part_vi_values({"line42": []})
        with self.assertRaisesRegex(WorkpaperError, "must be lists"):
            part_vi_values({"line42": {}, "line43": [], "line44": "0.00"})
        good = part_vi(current_year=[row()])
        bad = dict(good, line42=[dict(good["line42"][0], f="abc")])
        with self.assertRaisesRegex(WorkpaperError, "column \\(f\\) must be a money amount"):
            part_vi_values(bad)
        bad = dict(good, line42=[dict(good["line42"][0], a="")])
        with self.assertRaisesRegex(WorkpaperError, "column \\(a\\) must be one line of text"):
            part_vi_values(bad)
        bad = dict(good, line42=[{"a": "x"}])
        with self.assertRaisesRegex(WorkpaperError, "needs columns a, b, c, d, e and f"):
            part_vi_values(bad)

    def test_section_c_marks_yes_and_no_for_all_five_lines(self):
        result = section_c({"37": "No", "38": "Yes", "39": "No", "40": "No", "41": "Yes"})
        self.assertEqual(section_c_values(result), {
            (3, "cb2"): "X", (3, "cb3"): "X", (3, "cb6"): "X", (3, "cb8"): "X", (3, "cb9"): "X"})
        result = section_c({"37": "No", "38": "No", "39": "No", "40": "Yes", "41": "No"})
        self.assertEqual(section_c_values(result), {
            (3, "cb2"): "X", (3, "cb4"): "X", (3, "cb6"): "X", (3, "cb7"): "X", (3, "cb10"): "X"})

    def test_section_c_bad_inputs_are_refused(self):
        with self.assertRaisesRegex(WorkpaperError, "exceptions list"):
            section_c_values({"answers": {}})
        with self.assertRaisesRegex(WorkpaperError, "lines 37, 38, 39, 40 or 41"):
            section_c_values({"exceptions": ["99"]})
        with self.assertRaisesRegex(WorkpaperError, "list of line numbers"):
            section_c_values({"exceptions": ["40", "40"]})
        with self.assertRaisesRegex(WorkpaperError, "list of line numbers"):
            section_c_values({"exceptions": "40"})

    def test_extra_values_merge_and_unknown_or_duplicate_keys_are_refused(self):
        part = part_vi(current_year=[row()])
        sec = section_c({"37": "Yes", "38": "No", "39": "No", "40": "No", "41": "No"})
        values = form_values(part_vi=part, section_c=sec, extra={(1, "1"): "1200.00", (2, "21"): "75.00"})
        self.assertEqual(values[(1, "1")], "1200.00")
        self.assertEqual(values[(2, "21")], "75.00")
        self.assertEqual(values[(3, "44")], "600.00")
        self.assertEqual(values[(3, "cb1")], "X")
        with self.assertRaisesRegex(WorkpaperError, "given twice"):
            form_values(part_vi=part, extra={(3, "44"): "600.00"})
        with self.assertRaisesRegex(WorkpaperError, "given twice"):
            form_values(section_c=sec, extra={(3, "cb1"): "X"})
        with self.assertRaisesRegex(WorkpaperError, "no verified field"):
            form_values(extra={(3, "nope"): "1"})
        with self.assertRaisesRegex(WorkpaperError, "no verified field"):
            form_values(extra={(9, "1"): "1"})
        with self.assertRaisesRegex(WorkpaperError, "\\(page, key\\) pairs"):
            form_values(extra={"p1:1": "1200.00"})
        with self.assertRaisesRegex(WorkpaperError, "\\(page, key\\) pairs"):
            form_values(extra={("1", "1"): "1200.00"})
        with self.assertRaisesRegex(WorkpaperError, "must be text"):
            form_values(extra={(1, "1"): 1200})
        with self.assertRaisesRegex(WorkpaperError, "mapping of \\(page, key\\) pairs"):
            form_values(extra=[(1, "1")])

    def test_build_refuses_bad_copy_and_empty_values(self):
        with self.assertRaisesRegex(PrintSetError, "Copy must be one of"):
            build_4562_pdf({(3, "44"): "600.00"}, "/nonexistent", copy="everyone")
        with self.assertRaisesRegex(PrintSetError, "no values to print"):
            build_4562_pdf({}, "/nonexistent")
        with self.assertRaisesRegex(PrintSetError, "template f4562--2025.pdf is not in"):
            build_4562_pdf({(3, "44"): "600.00"}, "/nonexistent")


@unittest.skipUnless(HAVE_TEMPLATE, "needs the pinned 2025 Form 4562 template")
class PdfTests(unittest.TestCase):
    def _pdf(self):
        part = part_vi(
            current_year=[row(),
                          row(description="Org costs", date_amortization_begins="2025-03-01",
                              amortizable_amount="5000.00", code_section="248", percentage="0.10",
                              period_months=None)],
            prior_year=[row(description="Lease bonus", date_amortization_begins="2023-01-01",
                            amortizable_amount="12000.00", code_section="1", period_months=60)])
        sec = section_c({"37": "No", "38": "Yes", "39": "No", "40": "No", "41": "No"})
        return build_4562_pdf(form_values(part_vi=part, section_c=sec), TEMPLATES)

    def test_filled_pdf_text_lands_in_the_printed_page3_boxes(self):
        pdf = self._pdf()
        self.assertTrue(pdf.startswith(b"%PDF"))
        reader = PdfReader(io.BytesIO(pdf))
        self.assertEqual(len(reader.pages), 3)
        text = reader.pages[2].extract_text() or ""
        for expected in ("Startup costs", "Org costs", "2025-07-01", "2025-03-01", "18000.00", "5000.00",
                         "195", "248", "180 months", "10%", "600.00", "500.00", "2400.00", "3500.00"):
            self.assertIn(expected, text)
        # The line 43 description row is not printed on the form; only its column (f) total is.
        self.assertNotIn("Lease bonus", text)
        import pymupdf
        doc = pymupdf.open(stream=pdf, filetype="pdf")
        page = doc[2]
        found = {}
        for x0, y0, x1, y1, word, *_ in page.get_text("words"):
            found.setdefault(word, []).append((x0, y0, x1, y1))
        # Printed row boxes on page 3: line 42 rows at y=288 and y=300; lines 43/44 at y=312/324.
        for word, top in (("Startup", 288), ("Org", 300), ("2400.00", 312), ("3500.00", 324)):
            matches = [box for box in found.get(word, []) if abs(box[1] - top) < 6]
            self.assertTrue(matches, f"{word!r} did not land in the y={top} box: {found.get(word)}")

    def test_section_c_marks_render_in_the_yes_and_no_columns(self):
        import pymupdf
        doc = pymupdf.open(stream=self._pdf(), filetype="pdf")
        page = doc[2]
        zoom = 2

        def ink(x, y):
            # Count dark pixels inside a check box rectangle (12 x 12 pt, 1 pt inset) at 144 dpi.
            clip = pymupdf.Rect(x + 1, y + 1, x + 11, y + 11)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip)
            samples = pix.samples
            return sum(1 for i in range(0, len(samples), pix.n) if samples[i] < 128)

        # Answers: 37 No, 38 Yes, 39 No, 40 No, 41 No.  Yes column x=526.8, No column x=555.6.
        for index, (row_top, yes) in enumerate(zip((132.0, 150.0, 168.0, 186.0, 204.0),
                                                   (False, True, False, False, False))):
            marked, clear = (526.8, 555.6) if yes else (555.6, 526.8)
            self.assertGreater(ink(marked, row_top), 50, f"question {37 + index} mark")
            self.assertEqual(ink(clear, row_top), 0, f"question {37 + index} clear box")

    def test_fill_form_refuses_an_unmapped_line(self):
        with self.assertRaises(WorkpaperError):
            fill_form("4562", 2025, TEMPLATES / "f4562--2025.pdf", {(3, "nope"): "1.00"})

    def test_build_4562_pdf_returns_the_filled_template(self):
        pdf = build_4562_pdf({(3, "44"): "600.00"}, TEMPLATES)
        self.assertEqual(len(PdfReader(io.BytesIO(pdf)).pages), 3)


if __name__ == "__main__":
    unittest.main()
