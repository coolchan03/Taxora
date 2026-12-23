"""Core supporting 2025 forms mapped 2026-12-23: screens, print order, and real fills of the pinned PDFs."""
import unittest
from io import BytesIO
from pathlib import Path

from taxora import form_screens
from taxora.field_map_generated import field_for, field_type
from taxora.pdf_fill import fill_form
from taxora.print_set import order_forms

FORMS = ("1040s 1040s1a 1040sei 1040sh 1040sj 1040sr 1040v 1040x 5329 6781 7203 8611 8859 8889 8993 8995aa 8995ad 8825sa "
         "1120sn 1120ssd 1120x").split()
PDFS = Path(__file__).resolve().parent.parent / "references" / "federal" / "irs" / "2025"


def lines(form):
    return {(f.name.split(":")[1], f.line) for s in form_screens.sections_for(form) for f in s.fields}


class CoreSupportMapTests(unittest.TestCase):
    def test_every_form_has_a_screen_with_captions_and_real_fields(self):
        for form in FORMS:
            self.assertIn(form, form_screens.available_forms())
            for section in form_screens.sections_for(form):
                for field in section.fields:
                    self.assertNotEqual(field.caption, f"Line {field.line}", field.name)
                    _, page, line = field.name.split(":")
                    name = field_for(form, 2025, int(page[1:]), line)
                    self.assertEqual(field_type(form, 2025, name) == "/Btn", field.kind == "choice", field.name)

    def test_reserved_boxes_have_no_field(self):
        self.assertFalse({l for l in lines("1040x") if l[1].split(".")[0] in ("9", "24", "26", "28", "29")})
        self.assertNotIn(("p2", "25.d"), lines("7203"))
        self.assertFalse({l for l in lines("8825sa") if l[1].split(".")[0] in map(str, range(21, 30))})
        self.assertNotIn(("p1", "1a.g"), lines("1120ssd"))

    def test_attachment_order(self):
        self.assertEqual(order_forms("1040", ["8889", "1040sh", "1040s1a", "1040s2", "1040s1"]),
                         ["1040", "1040s1", "1040s1a", "1040s2", "1040sh", "8889"])
        self.assertEqual(order_forms("1040s", ["5329"]), ["1040s", "5329"])

    def test_counts_are_text_and_amounts_are_money(self):
        self.assertEqual(form_screens.print_values("1040s1a", {"1040s1a:p1:11": "3", "1040s1a:p1:12": "300"}),
                         {(1, "11"): "3", (1, "12"): "300.00"})

    def test_values_land_in_the_official_pdf(self):
        from pypdf import PdfReader
        cases = {"1040s1a": {(1, "13"): "4700.00", (2, "36b"): "6000.00", (2, "38"): "10700.00"},
                 "1040x": {(1, "1.A"): "50000.00", (1, "1.B"): "1200.00", (1, "1.C"): "51200.00"},
                 "8889": {(1, "13"): "4300.00"}, "7203": {(2, "47.e"): "812.00"}}
        for form, values in cases.items():
            pdf = PDFS / f"f{form}--2025.pdf"
            if not pdf.is_file():
                self.skipTest("the pinned PDFs are not in this checkout")
            out = fill_form(form, 2025, pdf, values)
            text = "".join(p.extract_text() for p in PdfReader(BytesIO(out)).pages)
            for value in values.values():
                self.assertIn(value, text, form)


if __name__ == "__main__":
    unittest.main()
