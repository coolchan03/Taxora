"""Official-form review-copy printing for the 2018-2020 Form 1040 core.

Maps are built from the pinned 2018-2020 IRS PDFs and visually checked.  These
tests use synthetic engine results; no PDF from another year is used.
"""
import hashlib
import json
import tempfile
import unittest
from decimal import Decimal as D
from io import BytesIO
from pathlib import Path
from unittest import mock

from pypdf import PdfReader

from taxora import field_map_generated as maps
from taxora.field_map import FieldMapError
from taxora.prior_years import engine
from taxora.prior_years import printing_2018_2020 as printing

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "data" / "pdf_field_maps"
REFS = ROOT / "references" / "federal" / "irs"
PINS = ROOT / "data" / "irs-2018-2023-pdf-sha256.json"
YEARS = (2018, 2019, 2020)
COMMON = ("1040", "1040s1", "1040s2", "1040s3", "1040sb", "1040sc", "1040sse")


def forms_for(year):
    return COMMON + (("1040s4", "1040s5") if year == 2018 else ())


def has_refs():
    return all((REFS / str(y) / f"f{form}--{y}.pdf").is_file() for y in YEARS for form in forms_for(y))


def full_result(year):
    sc = engine.schedule_c(year, {"1": "10000", "8": "500"})
    se = engine.schedule_se(year, line_2="10000")
    sb = engine.schedule_b(year, [("Sample Bank", "100")], [])
    result = engine.form1040(year, "single", lines={"1": "50000"}, schedule_b_result=sb,
                             schedule_c_results=[sc], schedule_se_results=[se])
    return result, sb, sc, se


class PriorMap2018To2020Tests(unittest.TestCase):
    def test_maps_are_visually_checked_and_match_the_pinned_pdfs(self):
        pins = {x["file"]: x for x in json.loads(PINS.read_text(encoding="utf-8"))["files"]}
        for year in YEARS:
            for form in forms_for(year):
                with self.subTest(year=year, form=form):
                    path = MAPS / f"{form}-{year}.json"
                    data = json.loads(path.read_text(encoding="utf-8"))
                    self.assertEqual((data["form"], data["year"]), (form, year))
                    pin = pins[f"f{form}--{year}.pdf"]
                    self.assertEqual(data["sha256"], pin["sha256"])
                    self.assertEqual(data["source"], pin["url"])
                    self.assertEqual(data["review"]["status"], "visually_checked")
                    self.assertTrue(data["review"]["pages"])
                    inventory = {i["field"] for i in data["inventory"]}
                    fields = list(data["mapped"].values())
                    self.assertTrue(set(fields) <= inventory)
                    self.assertEqual(len(fields), len(set(fields)))
                    for key in data["mapped"]:
                        self.assertRegex(key, r"^p\d+:[0-9]{1,2}[a-z]{0,2}$")
                    ref = REFS / str(year) / f"f{form}--{year}.pdf"
                    if ref.is_file():
                        self.assertEqual(hashlib.sha256(ref.read_bytes()).hexdigest(), data["sha256"])

    def test_reserved_and_list_lines_are_not_mapped(self):
        self.assertNotIn("p1:5", maps.mapped_lines("1040", 2018))
        for line in ("22", "12a", "17a", "17b", "17c", "17d"):
            self.assertIn(f"p3:{line}", maps.mapped_lines("1040", 2018))
        self.assertIn("p2:11a", maps.mapped_lines("1040", 2019))
        self.assertIn("p2:11b", maps.mapped_lines("1040", 2019))
        self.assertNotIn("52", maps.mapped_lines("1040s3", 2018))
        for reserved in ("65", "67a", "67b"):
            self.assertNotIn(reserved, maps.mapped_lines("1040s5", 2018))
        for year in YEARS:
            with self.subTest(year=year):
                self.assertNotIn("27b", maps.mapped_lines("1040sc", year))
                self.assertEqual(sorted(maps.mapped_lines("1040sb", year)), ["p1:2", "p1:3", "p1:4", "p1:6"])
        self.assertNotIn("13b", maps.mapped_lines("1040s3", 2019))
        self.assertNotIn("13b", maps.mapped_lines("1040s3", 2020))

    def test_printed_line_fields_are_served(self):
        for year, lines in (
            (2018, (("1040", 3, "1"), ("1040", 3, "22"), ("1040", 3, "12a"), ("1040", 3, "17d"),
                    ("1040s1", 1, "36"), ("1040s3", 1, "55"),
                    ("1040s4", 1, "63"), ("1040s5", 1, "75"), ("1040sse", 2, "13"))),
            (2019, (("1040", 2, "1"), ("1040", 2, "11a"), ("1040", 3, "24"), ("1040s2", 1, "10"), ("1040sse", 2, "12"))),
            (2020, (("1040", 1, "1"), ("1040", 2, "38"), ("1040s3", 1, "13"), ("1040sse", 2, "26"))),
        ):
            for form, page, line in lines:
                with self.subTest(year=year, form=form, line=line):
                    self.assertTrue(maps.field_for(form, year, page, line))

    def test_printable_forms_and_bad_year(self):
        for year in YEARS:
            self.assertEqual(printing.printable_forms(year), forms_for(year))
        for bad in (2017, 2021, 2024, "2020", None):
            with self.assertRaises(ValueError):
                printing.printable_forms(bad)


@unittest.skipUnless(has_refs(), "pinned 2018-2020 reference PDFs are not present")
class PriorPrint2018To2020Tests(unittest.TestCase):
    def test_build_pdf_fills_the_core_set_for_each_year(self):
        for year in YEARS:
            with self.subTest(year=year):
                result, sb, sc, se = full_result(year)
                pdf, manifest = printing.build_pdf(
                    result, REFS / str(year), schedule_b=sb, schedule_c=[sc], schedule_se=[se], copy="client")
                self.assertTrue(pdf.startswith(b"%PDF"))
                self.assertTrue(manifest["review_copy"])
                self.assertFalse(manifest["filing_ready"])
                self.assertFalse(manifest["efile"])
                self.assertIn("NOT FOR FILING", manifest["warning"])
                expected = ["1040", "1040s1", "1040s2", "1040s3"] + (["1040s4", "1040s5"] if year == 2018 else []) + ["1040sb", "1040sc", "1040sse"]
                self.assertEqual([f["form"] for f in manifest["forms"]], expected)
                self.assertEqual(manifest["pages"], len(PdfReader(BytesIO(pdf)).pages))
                self.assertEqual(manifest["forms"][0]["first_page"], 1)
                for entry in manifest["forms"]:
                    self.assertEqual(len(entry["template_sha256"]), 64)
                reader = PdfReader(BytesIO(pdf))
                text = "\n".join(page.extract_text() or "" for page in reader.pages)
                self.assertIn("50000.00", text)
                self.assertIn("10000.00", text)
                self.assertIn("100.00", text)

    def test_minimum_return_prints_1040_and_income_schedules(self):
        result = engine.form1040(2020, "single", lines={"1": "50000"})
        pdf, manifest = printing.build_pdf(result, REFS / "2020")
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1040", "1040s1", "1040s2", "1040s3"])
        self.assertGreater(manifest["pages"], 4)

    def test_wrong_year_and_unmapped_or_non_amount_lines_refuse(self):
        result, sb, sc, se = full_result(2020)
        for bad_result, kwargs, match in (
            (dict(result, tax_year=2017), {}, "2018-2020"),
            (dict(result, lines={**result["lines"], "99": D("1.00")}), {}, "no visually checked"),
            (dict(result, lines={**result["lines"], "1": ["bad"]}), {}, "not a printed amount"),
            (result, {"schedule_b": dict(sb, tax_year=2019)}, "not for this tax year"),
            (result, {"schedule_c": [dict(sc, tax_year=2019)]}, "not for this tax year"),
            (result, {"schedule_se": [dict(se, tax_year=2019)]}, "not for this tax year"),
            (result, {"copy": "draft"}, "Copy must be"),
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError) as caught:
                printing.build_pdf(bad_result, REFS / "2020", **kwargs)
            self.assertRegex(str(caught.exception), match)

    def test_schedule_ties_are_checked_before_filling(self):
        result, sb, sc, se = full_result(2018)
        cases = (
            (dict(schedule_b=dict(sb, **{"4": D("999.00")})), "Schedule B line 4"),
            (dict(schedule_b=dict(sb, **{"6": D("999.00")})), "Schedule B line 6"),
            (dict(schedule_c=[dict(sc, **{"31": D("999.00")})]), "Schedule C line 31"),
            (dict(schedule_se=[dict(se, **{"12": D("999.00")})]), "Schedule SE line 12"),
            (dict(schedule_se=[dict(se, **{"13": D("999.00")})]), "Schedule SE line 13"),
        )
        for kwargs, match in cases:
            with self.subTest(match=match), self.assertRaises(ValueError) as caught:
                printing.build_pdf(result, REFS / "2018", **kwargs)
            self.assertIn(match, str(caught.exception))

    def test_unreviewed_map_and_missing_or_tampered_template_refuse(self):
        result = engine.form1040(2019, "single", lines={"1": "50000"})
        with mock.patch.object(maps, "field_for", side_effect=FieldMapError("field map is not visually checked")):
            with self.assertRaises(ValueError) as caught:
                printing.build_pdf(result, REFS / "2019")
            self.assertIn("not visually checked", str(caught.exception))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError) as caught:
                printing.build_pdf(result, Path(tmp))
            self.assertIn("not in the template folder", str(caught.exception))
            template = Path(tmp) / "f1040--2019.pdf"
            data = bytearray((REFS / "2019" / "f1040--2019.pdf").read_bytes())
            data[-20] ^= 0xFF
            template.write_bytes(bytes(data))
            with self.assertRaises(ValueError) as caught:
                printing.build_pdf(result, Path(tmp))
            self.assertIn("does not match its pinned SHA-256", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
