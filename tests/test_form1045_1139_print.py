"""Print maps, screens and PDF fills for the 2025 Forms 1045 and 1139."""
import unittest
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from taxora import form1045, form1139, form_screens
from taxora.pdf_fill import fill_form
from taxora.print_from_calc import entry_values, form1045_lines, form1139_lines

PDFS = Path(__file__).resolve().parent.parent / "references" / "federal" / "irs" / "2025"


def year(label, before, after):
    return {"label": label, "before": before, "after": after}


class MapStructureTests(unittest.TestCase):
    def test_maps_are_checked_and_fields_unique(self):
        for form in ("1045", "1139"):
            self.assertIn(form, form_screens.available_forms())
            data = form_screens._map(form)
            self.assertEqual(data["review"]["status"], "visually_checked")
            self.assertEqual(data["review"]["pages"], [1, 2])
            fields = list(data["mapped"].values())
            self.assertEqual(len(fields), len(set(fields)), form)
            for section in form_screens.sections_for(form):
                for field in section.fields:
                    self.assertNotEqual(field.caption, f"Line {field.line}", field.name)

    def test_reserved_line_28_is_not_mapped_on_1045(self):
        data = form_screens._map("1045")
        self.assertFalse([k for k in data["mapped"] if ":28." in k or k.endswith(":28")])

    def test_line_31_and_32_use_the_applicable_columns(self):
        d1045 = form_screens._map("1045")
        self.assertEqual([k for k in d1045["mapped"] if k.startswith("p2:31.")],
                         ["p2:31.y1a", "p2:31.y2a", "p2:31.y3a"])
        self.assertEqual([k for k in d1045["mapped"] if k.startswith("p2:32.")],
                         ["p2:32.y1b", "p2:32.y2b", "p2:32.y3b"])
        d1139 = form_screens._map("1139")
        self.assertEqual([k for k in d1139["mapped"] if k.startswith("p2:27.")],
                         ["p2:27.y1a", "p2:27.y2a", "p2:27.y3a"])
        self.assertEqual([k for k in d1139["mapped"] if k.startswith("p2:28.")],
                         ["p2:28.y1b", "p2:28.y2b", "p2:28.y3b"])


class Form1045PrintTests(unittest.TestCase):
    def result(self):
        return form1045.calculate(
            columns=[
                year("2023", {"11": "50000", "12": "15000", "14": "0", "16": "4000"},
                     {"10": "10000", "11": "40000", "12": "15000", "14": "0", "16": "2500"}),
                year("2024", {"11": "70000", "12": "20000", "14": "0", "16": "7000", "21": "500"},
                     {"10": "10000", "11": "60000", "12": "20000", "14": "0", "16": "5800", "21": "500"}),
            ],
            claim={"1a": "20000"}, claim_of_right_overpayment="300", reviewed=True)

    def test_flattened_keys_hit_the_mapped_boxes(self):
        result = self.result()
        flat = form1045_lines(result)
        values, unmapped = entry_values("1045", flat)
        self.assertEqual(unmapped, [])
        self.assertEqual(values["1045:p1:1a"], "20000.00")
        self.assertEqual(values["1045:p1:13.y1b"], "35000.00")
        self.assertEqual(values["1045:p2:30.y2b"], "6500.00")
        self.assertEqual(values["1045:p2:31.y1a"], "2500.00")
        self.assertEqual(values["1045:p2:32.y1b"], "1500.00")
        self.assertEqual(values["1045:p2:32.y2b"], "1200.00")
        self.assertEqual(values["1045:p2:33"], "300.00")
        self.assertNotIn("1045:p2:32.y3b", values)

    def test_values_land_in_the_official_pdf(self):
        pdf = PDFS / "f1045--2025.pdf"
        if not pdf.is_file():
            self.skipTest("the pinned PDF is not in this checkout")
        values = form_screens.print_values("1045", entry_values("1045", form1045_lines(self.result()))[0])
        out = fill_form("1045", 2025, pdf, values)
        text = "".join(p.extract_text() for p in PdfReader(BytesIO(out)).pages)
        for amount in ("20000.00", "35000.00", "1500.00", "1200.00", "300.00"):
            self.assertIn(amount, text)


class Form1139PrintTests(unittest.TestCase):
    def result(self):
        return form1139.calculate(
            columns=[year("2024", {"11": "80000", "12": "0", "14": "0", "16": "16800"},
                          {"11": "80000", "12": "0", "14": "30000", "16": "7500"})],
            claim={"1a": "30000"}, claim_of_right_overpayment="100", reviewed=True)

    def test_flattened_keys_hit_the_mapped_boxes(self):
        result = self.result()
        values, unmapped = entry_values("1139", form1139_lines(result))
        self.assertEqual(unmapped, [])
        self.assertEqual(values["1139:p1:1a"], "30000.00")
        self.assertEqual(values["1139:p2:15.y1b"], "80000.00")
        self.assertEqual(values["1139:p2:15.y1a"], "50000.00")
        self.assertEqual(values["1139:p2:27.y1a"], "7500.00")
        self.assertEqual(values["1139:p2:28.y1b"], "9300.00")
        self.assertEqual(values["1139:p2:29"], "100.00")
        self.assertNotIn("1139:p2:28.y2b", values)

    def test_values_land_in_the_official_pdf(self):
        pdf = PDFS / "f1139--2025.pdf"
        if not pdf.is_file():
            self.skipTest("the pinned PDF is not in this checkout")
        values = form_screens.print_values("1139", entry_values("1139", form1139_lines(self.result()))[0])
        out = fill_form("1139", 2025, pdf, values)
        text = "".join(p.extract_text() for p in PdfReader(BytesIO(out)).pages)
        for amount in ("30000.00", "80000.00", "7500.00", "9300.00", "100.00"):
            self.assertIn(amount, text)


class DirectDepositPrintTests(unittest.TestCase):
    def test_direct_deposit_fields_fill_the_official_pdfs(self):
        pdfs = [PDFS / "f1045--2025.pdf", PDFS / "f1139--2025.pdf"]
        if not all(p.is_file() for p in pdfs):
            self.skipTest("the pinned PDFs are not in this checkout")
        cases = (("1045", form1045, "w86", "w87", "cb2", "savings"),
                 ("1139", form1139, "w116", "w117", "cb1", "checking"))
        for form, module, routing_line, account_line, box, kind in cases:
            with self.subTest(form=form):
                fields = module.direct_deposit(routing_number="011000015", account_number="123456789",
                                               account_type=kind)
                values = form_screens.print_values(form, fields)
                self.assertEqual(values[(2, routing_line)], "011000015")
                self.assertEqual(values[(2, account_line)], "123456789")
                self.assertEqual(values[(2, box)], "X")
                out = fill_form(form, 2025, PDFS / f"f{form}--2025.pdf", values)
                text = "".join(p.extract_text() for p in PdfReader(BytesIO(out)).pages).replace(" ", "")
                self.assertIn("011000015", text)
                self.assertIn("123456789", text)


if __name__ == "__main__":
    unittest.main()
