"""Print tests for the 2025 Schedule K-2/K-3 (Form 1065) Parts VII-XIII pages.

Synthetic values; checks the pinned widget layouts and that each filled page carries the
reviewed result values.  No filing-readiness claim.
"""
import io
import unittest
from pathlib import Path

from pypdf import PdfReader

from taxora import (field_map_generated as maps, k2k3_pages_print as pages,
                    k2k3_remaining as rem, k3_parts_11_12_13 as k313)

REFS = Path(__file__).resolve().parents[1] / "references" / "federal" / "irs" / "2025"
PDFS = (REFS / "f1065sk2--2025.pdf", REFS / "f1065sk3--2025.pdf")
ID2 = {"name": "Test LP", "ein": "00-0000000"}
ID3 = {**ID2, "partner_name": "Partner A", "partner_tin": "00-0000001"}


def page_text(data):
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


def part7():
    result = rem.pfic_disposition_rows([
        {"item": "A", "name": "PFIC One", "amount_realized": "100.00", "tax_basis": "60.00"},
    ], reviewed=True)
    result["rows"][0].update(id="98-1", ordinary_earnings="10.00")
    section1 = [{"item": "A", "name": "PFIC One", "id": "98-1", "address": "1 Main St",
                 "tax_year_begin": "20250101", "tax_year_end": "20251231",
                 "share_class": "Class A", "dates_acquired": "20240101", "total_shares": "10",
                 "total_value": "12.00", "election_code": "Q", "k": True}]
    return result, section1


def part8():
    unit = {"unit": "Unit 1", "country": "UK", "share_net_income": "10.00",
            "cfc_total_net_income": "20.00", "current_year_taxes": "3.00"}
    return rem.part8_960({
        "line1": {"a": [unit, {**unit, "unit": "Unit 2"}]},
        "line2": {"country": "UK", "share_net_income": "1.00",
                  "cfc_total_net_income": "2.00", "current_year_taxes": "0.00"},
        "line3": [unit], "line4": [unit],
    }, reviewed=True)


P8_HEADER = {"cfc_ein": "98-2", "category": "PAS", "grouping": "G1",
             "functional_currency": "GBP", "multiple_countries": True,
             "us_source": False, "foreign_oil_gas": False}


def part9():
    return rem.part9_beat(
        section1={str(i): {"a": "100.00", "b": "40.00"} for i in range(1, 5)} | {"5": {"a": "0.00"}},
        section2={**{i: {"a": "10.00", "b": "5.00", "c": "5.00"}
                      for i in ("7", "8", "9", "10a", "10b", "11", "12", "13", "14a", "14b", "15", "16")},
                  "17": {"c": "20.00"}, "18": {"c": "10.00"}}, reviewed=True)


def part10():
    zeros = {c: "0.00" for c in "abcdefg"}
    gross = {str(i): dict(zeros) for i in range(1, 21)}
    deductions = {str(i): dict(zeros) for i in range(1, 24)}
    gross["1"].update(a="100.00", c="500.00", d="200.00")
    return rem.part10_foreign_partner(gross_income=gross, deductions=deductions, reviewed=True)


P11 = rem.part11_871m(periods=[{"begin": "2025-01-01", "end": "2025-06-30",
                                "dividends": "0.12344", "dividend_equivalents": "0.0075"}],
                      covered=True, units="1000", reviewed=True)
P12 = rem.part12_qdd(lines={"1": {"gross": "10000.00", "rate": "0.30"},
                            "5a": {"gross": "1000.00", "rate": "0.30"}},
                     qdd={"name": "QDD Co", "schedule": "Q-1", "of": "QDD",
                          "begin": "01/01", "begin_year": "2025", "end": "12/31", "end_year": "2025"},
                     reviewed=True)


class RemainingLayouts(unittest.TestCase):
    def test_widget_boundaries_exist_on_the_pinned_maps(self):
        for form, page, suffix in (
                ("1065sk2", 12, "w122"), ("1065sk2", 12, "cb48"),
                ("1065sk2", 13, "w182"), ("1065sk2", 14, "w158"), ("1065sk2", 14, "cb3"),
                ("1065sk2", 15, "w38"), ("1065sk2", 15, "w96"),
                ("1065sk2", 16, "w17"), ("1065sk2", 16, "w164"),
                ("1065sk2", 17, "w188"), ("1065sk2", 18, "w60"),
                ("1065sk2", 19, "w85"), ("1065sk2", 19, "cb1"),
                ("1065sk3", 14, "w184"), ("1065sk3", 15, "w160"),
                ("1065sk3", 16, "w98"), ("1065sk3", 16, "w43"),
                ("1065sk3", 17, "w19"), ("1065sk3", 17, "w166"),
                ("1065sk3", 18, "w190"), ("1065sk3", 19, "w62"),
                ("1065sk3", 20, "w87"), ("1065sk3", 20, "cb1"),
                ("1065sk3", 21, "cb5")):
            maps.field_for(form, 2025, page, suffix)
        self.assertEqual(pages.NOT_BUILT, ())
        self.assertIn("XIII", pages.SUPPORTED["1065sk3"])
        self.assertNotIn("XIII", pages.SUPPORTED["1065sk2"])


@unittest.skipUnless(all(p.is_file() for p in PDFS), "pinned 2025 PDFs are absent")
class RemainingPrint(unittest.TestCase):
    def test_part7_k2_and_k3(self):
        result, section1 = part7()
        p12, p13 = pages.k2_part7_pages(result, REFS, section1=section1, **ID2)
        t12, t13 = page_text(p12), page_text(p13)
        for value in ("Class A", "1 Main St", "12.00", "Test LP", "00-0000000"):
            self.assertIn(value, t12)
        for value in ("PFIC One", "98-1", "10.00", "100.00", "60.00", "40.00"):
            self.assertIn(value, t13)
        self.assertIn("1.2 w", t12)
        k12, k13 = pages.k3_part7_pages(result, REFS, section1=section1, **ID3)
        for value in ("Partner A", "00-0000001", "PFIC One", "40.00"):
            self.assertIn(value, page_text(k13 if value == "40.00" else k12))
        with self.assertRaises(ValueError):
            pages.k2_part7_pages(result, REFS, section1=[section1[0]] * 13, **ID2)

    def test_part8_k2_and_k3(self):
        result = part8()
        for function, identity in ((pages.k2_part8_pages, ID2), (pages.k3_part8_pages, ID3)):
            p1, p2 = function(result, REFS, header=P8_HEADER, **identity)
            t1, t2 = page_text(p1), page_text(p2)
            for value in ("98-2", "PAS", "G1", "GBP", "Unit 1", "Unit 2", "20.00"):
                self.assertIn(value, t1)
            for value in ("UK", "1.00", "41.00", "82.00", "12.00"):
                self.assertIn(value, t2)
            self.assertIn("1.2 w", t1)
        bad = part8()
        bad["lines"]["1a"]["units"].append(bad["lines"]["1a"]["units"][0])
        with self.assertRaises(ValueError):
            pages.k2_part8_pages(bad, REFS, header=P8_HEADER, **ID2)

    def test_part9_k2_and_k3(self):
        result = part9()
        for function, identity in ((pages.k2_part9_pages, ID2), (pages.k3_part9_pages, ID3)):
            p1, p2 = function(result, REFS, **identity)
            t1, t2 = page_text(p1), page_text(p2)
            for value in ("60.00", "5.00", "20.00", "10.00"):
                self.assertIn(value, t1)
            for value in ("10.00", "30.00"):
                self.assertIn(value, t2)

    def test_part10_k2_and_k3(self):
        result = part10()
        for function, identity in ((pages.k2_part10_pages, ID2), (pages.k3_part10_pages, ID3)):
            p1, p2, p3 = function(result, REFS, **identity)
            t1, t2, t3 = page_text(p1), page_text(p2), page_text(p3)
            for value in ("100.00", "500.00", "200.00"):
                self.assertIn(value, t1)
            self.assertIn("100.00", t2)
            for value in ("100.00", "700.00"):
                self.assertIn(value, t3)
            self.assertEqual(len(PdfReader(io.BytesIO(p1)).pages), 1)

    def test_parts11_12_k2_and_k3(self):
        for function, identity in ((pages.k2_part11_12_page, ID2), (pages.k3_part11_12_page, ID3)):
            text = page_text(function(P11, P12, REFS, **identity))
            for value in ("QDD Co", "Q-1", "QDD", "01/01", "2025",
                          "10000.00", "3000.00", "1000.00", "300.00", "1235", "0075", "1310"):
                self.assertIn(value, text)
            self.assertIn("1.2 w", text)
        with self.assertRaises(ValueError):
            pages.k2_part11_12_page(P11, {**P12, "qdd": None}, REFS, **ID2)

    def test_part13_k3(self):
        result = k313.part13(outside_ordinary="10.00", outside_capital="20.00", line2="30.00",
                             line3="40.00", line4="0.00", line5="0.00", line7="5.00",
                             foreign_corporation=False, reviewed=True)
        pdf = pages.k3_part13_page(
            result, REFS, **ID3,
            transfer={"date": "20250101", "percentage": "50", "units": "10",
                      "capital": True, "material_change": False})
        text = page_text(pdf)
        for value in ("20250101", "50", "10", "30.00", "40.00", "5.00", "Partner A"):
            self.assertIn(value, text)
        self.assertIn("1.2 w", text)
        custom = pages.k3_part13_page(result, REFS, **ID3, lines={"1": "99.00", "8": "0.00"})
        self.assertIn("99.00", page_text(custom))


if __name__ == "__main__":
    unittest.main()
