"""Print tests for the 2025 Schedule K-2/K-3 (Form 1065) Parts V and VI official pages.

Synthetic values; checks the pinned widget layout tables against the PDF field names and
that the filled PDFs carry the values.  Parts VII-XIII are covered in
tests/test_k2k3_remaining_print.py.
"""
import io
import unittest
from datetime import date
from pathlib import Path

from pypdf import PdfReader

from taxora import k2_part5, k2_part6, k2k3_pages_print as pages, k3_part5, k3_part6, field_map_generated as maps

REFS = Path(__file__).resolve().parents[1] / "references" / "federal" / "irs" / "2025"
PDFS = (REFS / "f1065sk2--2025.pdf", REFS / "f1065sk3--2025.pdf")
P5 = [{"name": "Alpha Foreign Corp", "id": "11-1111111", "date": "20250115",
       "currency": "EUR", "e": "111.11", "f": "22.22", "g": "3.5",
       "j_qualified": True}]
P6 = [{"name": "CFC One", "id": "98-7654321", "tax_year_end": "20251231",
       "columns": {c: str(10 + i) for i, c in enumerate(k2_part6.COLUMNS)}}]
SHARES = {"Partner A": {"numerator": 1, "denominator": 1}}


def page_text(data):
    """Text and drawing commands of the single filled page, including flattened streams."""
    reader = PdfReader(io.BytesIO(data))
    assert len(reader.pages) == 1
    page = reader.pages[0]
    raw = page["/Contents"]
    parts = []
    for item in (raw if isinstance(raw, list) else [raw]):
        parts.append(item.get_object().get_data().decode("latin-1") if item is not None else "")
    return page.extract_text() + "".join(parts) + "".join(
        x.get_object().get_data().decode("latin-1")
        for x in page["/Resources"].get("/XObject", {}).values())


class LayoutTables(unittest.TestCase):
    def test_part_v_tables_match_the_pinned_widget_names(self):
        for form, page, suffix, part in (
                ("1065sk2", 10, "w3", "ColsA-E"), ("1065sk2", 10, "w78", "Cols_F-K"),
                ("1065sk3", 11, "w5", "ColsA-E"), ("1065sk3", 11, "w80", "Cols_F-K")):
            name = maps.field_for(form, 2025, page, suffix)
            self.assertIn(part, name)
            self.assertIn("LineA", name)
        self.assertEqual(len(pages.part_v_rows("1065sk2")), 15)
        self.assertEqual(len(pages.part_v_rows("1065sk3")), 15)
        self.assertEqual(pages.part_v_rows("1065sk2")[0]["j"], "cb1")
        self.assertEqual(pages.part_v_rows("1065sk2")[14]["a_to_e"],
                         ("w73", "w74", "w75", "w76", "w77"))
        self.assertEqual(pages.part_v_rows("1065sk3")[14]["f_to_i_k"],
                         ("w150", "w151", "w152", "w153", "w154"))

    def test_part_vi_tables_match_the_pinned_widget_names(self):
        for form, page, first_ag, first_hn in (
                ("1065sk2", 11, "w4", "w84"), ("1065sk3", 12, "w6", "w86")):
            self.assertIn("LineA", maps.field_for(form, 2025, page, first_ag))
            self.assertIn("LineA", maps.field_for(form, 2025, page, first_hn))
        self.assertEqual(len(pages.part_vi_rows("1065sk2")), 11)
        self.assertEqual(pages.part_vi_rows("1065sk2")[10]["a_to_g"][-1], "w80")
        self.assertEqual(pages.part_vi_rows("1065sk3")[10]["h_to_n"][-1], "w162")


@unittest.skipUnless(all(p.is_file() for p in PDFS), "pinned 2025 PDFs are absent")
class PartPrint(unittest.TestCase):
    def test_k2_part5_page(self):
        result = k2_part5.build(P5, reviewed=True)
        pdf = pages.k2_part5_page(result, REFS, name="Test LP", ein="00-0000000")
        text = page_text(pdf)
        for value in ("Test LP", "00-0000000", "Alpha Foreign Corp", "11-1111111",
                      "20250115", "EUR", "111.11", "22.22", "3.5", "388.89", "77.77"):
            self.assertIn(value, text)
        # A checked (j) box draws a stroke; an unchecked one does not.
        self.assertIn("1.2 w", text)
        blank = k2_part5.build([{**P5[0], "j_qualified": False}], reviewed=True)
        other = page_text(pages.k2_part5_page(blank, REFS, name="Test LP", ein="00-0000000"))
        self.assertNotIn("1.2 w", other)
        with self.assertRaises(ValueError):
            pages.k2_part5_page(result, REFS, name="", ein="00-0000000")

    def test_k2_part6_page(self):
        result = k2_part6.build(separate_category="PAS", us_source=True, cfcs=P6, reviewed=True)
        pdf = pages.k2_part6_page(result, REFS, name="Test LP", ein="00-0000000")
        text = page_text(pdf)
        for value in ("PAS", "CFC One", "98-7654321", "20251231", "10.00", "11.00",
                      "20.00", "Test LP", "00-0000000"):
            self.assertIn(value, text)
        self.assertIn("1.2 w", text)
        false_source = k2_part6.build(separate_category="PAS", us_source=False, cfcs=P6, reviewed=True)
        self.assertNotIn("1.2 w", page_text(pages.k2_part6_page(false_source, REFS, name="Test LP", ein="00-0000000")))
        with self.assertRaises(ValueError):
            pages.k2_part6_page({**result, "cfcs": result["cfcs"] * 12}, REFS, name="Test LP", ein="00-0000000")
        with self.assertRaises(ValueError):
            pages.k2_part6_page({**result, "separate_category": ""}, REFS, name="Test LP", ein="00-0000000")

    def test_k3_part5_page_from_schedules_k3_and_with_source_rows(self):
        out = k2_part5.schedules_k3(P5, SHARES, reviewed=True, pfic_as_to_partner={"Partner A": False})
        partner = out["k3"]["Partner A"]
        identity = {"name": "Test LP", "ein": "00-0000000", "partner_name": "Partner A", "partner_tin": "00-0000001"}
        full = page_text(pages.k3_part5_page(partner, REFS, **identity))
        for value in ("Test LP", "Partner A", "00-0000001", "Alpha Foreign Corp", "11-1111111",
                      "20250115", "EUR", "111.11", "22.22", "3.5", "388.89", "77.77"):
            self.assertIn(value, full)
        compact = k3_part5.part5(rows=[{"e": "111.11", "f": "22.22", "g": "3.5",
                                        "j_qualified": True, "pfic_as_to_partner": False}], reviewed=True)
        with self.assertRaisesRegex(ValueError, "source_rows"):
            pages.k3_part5_page(compact, REFS, **identity)
        source = [P5[0]]
        with_source = page_text(pages.k3_part5_page(compact, REFS, source_rows=source, **identity))
        for value in ("Alpha Foreign Corp", "111.11", "22.22", "3.5", "388.89", "77.77"):
            self.assertIn(value, with_source)
        with self.assertRaises(ValueError):
            pages.k3_part5_page(partner, REFS, name="Test LP", ein="00-0000000", partner_name="", partner_tin="00-0000001")

    def test_k3_part6_page_from_schedules_k3_and_compact_result(self):
        out = k2_part6.schedules_k3(separate_category="PAS", us_source=True, cfcs=P6,
                                    shares=SHARES, reviewed=True)
        partner = out["k3"]["Partner A"]
        identity = {"name": "Test LP", "ein": "00-0000000", "partner_name": "Partner A", "partner_tin": "00-0000001"}
        full = page_text(pages.k3_part6_page(partner, REFS, **identity))
        for value in ("Test LP", "Partner A", "PAS", "CFC One", "98-7654321", "20251231"):
            self.assertIn(value, full)
        compact = k3_part6.part6(separate_category="PAS", cfcs=[{
            "name": "CFC One", "ein": "98-7654321", "tax_year_end": date(2025, 12, 31),
            "columns": {c: "5.00" for c in k3_part6.COLUMNS}}], reviewed=True)
        with self.assertRaisesRegex(ValueError, "missing .* for printing|missing tax_year_end"):
            pages.k3_part6_page(compact, REFS, **identity)
        source = [{"id": "98-7654321", "tax_year_end": date(2025, 12, 31)}]
        with self.assertRaisesRegex(ValueError, "U.S.-source"):
            pages.k3_part6_page(compact, REFS, source_rows=source, **identity)
        text = page_text(pages.k3_part6_page(compact, REFS, source_rows=source, us_source=True, **identity))
        for value in ("CFC One", "98-7654321", "20251231", "5.00", "PAS", "Partner A"):
            self.assertIn(value, text)
        self.assertIn("1.2 w", text)


if __name__ == "__main__":
    unittest.main()
