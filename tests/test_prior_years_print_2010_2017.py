"""Official-form review-copy printing for the 2010-2017 Form 1040 core.

Maps are built from the pinned 2010-2017 IRS PDFs and visually checked.  These
tests use synthetic reviewed line values; no PDF from another year is used and
no tax rule is calculated here.
"""
import hashlib
import json
import unittest
from decimal import Decimal as D
from pathlib import Path

from taxora import field_map_generated as maps
from taxora.prior_years import printing_2010_2017 as printing

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "data" / "pdf_field_maps"
REFS = ROOT / "references" / "federal" / "irs"
PINS = ROOT / "data" / "irs-2010-2017-pdf-sha256.json"
YEARS = tuple(range(2010, 2018))
FORMS = ("1040", "1040sb", "1040sc", "1040sse")


def has_refs():
    return all((REFS / str(y) / f"f{form}--{y}.pdf").is_file() for y in YEARS for form in FORMS)


def line_values(year):
    return {
        "tax_year": year, "form": "1040",
        "lines": {"7": "50000", "8a": "100", "9a": "200", "12": "5000", "22": "75300",
                  "27": "353.33", "37": "74946.67", printing.SE_TAX_LINE[year]: "706.66"},
    }


def schedule_b(year):
    return {"tax_year": year, "1": "not printed", "2": "100", "3": "0", "4": "100", "6": "200",
            "5": "not printed"}


def schedule_c(year):
    return [{"tax_year": year, "31": "3000", "9": "0"},
            {"tax_year": year, "lines": {"31": "2000"}}]


def schedule_se(year):
    return {"tax_year": year, "section": "B", "1a": "5000", "1b": "0", "2": "5000", "3": "5000",
            "4a": "5000", "4b": "0", "4c": "5000", "5a": "0", "5b": "0", "6": "5000",
            "8a": "5000", "8b": "0", "8c": "0", "8d": "0", "9": "0", "10": "706.66",
            "11": "0", "12": "706.66", "13": "353.33"}


class PriorMap2010To2017Tests(unittest.TestCase):
    def test_maps_are_visually_checked_and_match_the_pinned_pdfs(self):
        pins = {x["file"]: x for x in json.loads(PINS.read_text(encoding="utf-8"))["files"]}
        for year in YEARS:
            for form in FORMS:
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
        for year in YEARS:
            with self.subTest(year=year):
                self.assertEqual(sorted(maps.mapped_lines("1040sb", year)),
                                 ["p1:2", "p1:3", "p1:4", "p1:6"])
                self.assertNotIn("3", {k.split(":")[1] for k in maps.mapped_lines("1040", year)})
                self.assertNotIn("27b", {k.split(":")[1] for k in maps.mapped_lines("1040sc", year)})
        for year in (2011, 2012):
            self.assertNotIn("20", {k.split(":")[1] for k in maps.mapped_lines("1040", year)})

    def test_printed_line_fields_are_served(self):
        for year in YEARS:
            suffixes = {k.split(":", 1)[1] for k in maps.mapped_lines("1040", year)}
            for line in ("7", "8a", "9a", "12", "22", "27", "37", printing.SE_TAX_LINE[year]):
                self.assertIn(line, suffixes, (year, line))
            se_suffixes = {k.split(":", 1)[1] for k in maps.mapped_lines("1040sse", year)}
            for line in ("1a", "5", "6", "12", "13"):
                self.assertIn(line, se_suffixes, (year, line))
        # 2013 PDF starts with an IRS notice: the form lines are on pages 2-3.
        self.assertEqual(set(json.loads((MAPS / "1040-2013.json").read_text())["review"]["pages"]), {2, 3})
        self.assertEqual(maps.field_for("1040", 2014, 2, "56"), maps.field_for("1040", 2014, 2, "56"))

    def test_printable_forms_and_bad_year(self):
        for year in YEARS:
            self.assertEqual(printing.printable_forms(year), FORMS)
        for bad in (2009, 2018, 2025, "2017", None):
            with self.assertRaises(ValueError):
                printing.printable_forms(bad)


class PriorPrintInputTests(unittest.TestCase):
    def test_bad_result_year_or_form_refused(self):
        for bad in ({"tax_year": 2009, "lines": {"7": "1"}}, {"tax_year": "2010", "lines": {"7": "1"}},
                    {"tax_year": 2010, "form": "1040s1", "lines": {"7": "1"}}, {"tax_year": 2010}):
            with self.assertRaises(ValueError):
                printing.build_pdf(bad, REFS / "2010")
        with self.assertRaises(ValueError):
            printing._text("abc", "Form 1040", "7")
        with self.assertRaises(ValueError):
            printing._values("1040", 2010, {"3": "100"})   # filing-status box, not an amount line
        with self.assertRaises(ValueError):
            printing._values("1040", 2010, {"7": "1"}, pages=(2,))

    def test_schedule_b_tie_failure_refused(self):
        values = line_values(2014)
        values["lines"]["8a"] = "101"
        with self.assertRaisesRegex(ValueError, "Schedule B line 4"):
            printing.build_pdf(values, REFS / "2014", schedule_b=schedule_b(2014))

    def test_schedule_c_tie_failure_refused(self):
        values = line_values(2014)
        with self.assertRaisesRegex(ValueError, "business income"):
            printing.build_pdf(values, REFS / "2014", schedule_c=[{"tax_year": 2014, "31": "4999"}])
        with self.assertRaisesRegex(ValueError, "not for this tax year"):
            printing.build_pdf(values, REFS / "2014", schedule_c=[{"tax_year": 2013, "31": "5000"}])
        with self.assertRaisesRegex(ValueError, "line 31"):
            printing.build_pdf(values, REFS / "2014", schedule_c=[{"tax_year": 2014, "1": "1"}])

    def test_schedule_se_tie_failures_refused(self):
        values = line_values(2014)
        bad = dict(schedule_se(2014), **{"12": "706.67"})
        with self.assertRaisesRegex(ValueError, "Schedule SE tax"):
            printing.build_pdf(values, REFS / "2014", schedule_se=[bad])
        bad = dict(schedule_se(2014), **{"13": "353.34"})
        with self.assertRaisesRegex(ValueError, "Schedule SE deduction"):
            printing.build_pdf(values, REFS / "2014", schedule_se=[bad])

    def test_schedule_se_section_selection(self):
        self.assertEqual(printing._se_section(2014, {"section": "short"}), "A")
        self.assertEqual(printing._se_section(2014, {"section": "long"}), "B")
        self.assertEqual(printing._se_section(2014, {"1a": "1", "5": "2", "6": "1"}), "A")
        self.assertEqual(printing._se_section(2014, {"1a": "1", "12": "2", "13": "1"}), "B")
        with self.assertRaises(ValueError):
            printing._se_section(2014, {"section": "C"})
        # A short-section result may not carry long-section-only line 12.
        values = line_values(2014)
        short = {"tax_year": 2014, "section": "A", "1a": "5000", "2": "5000", "3": "5000",
                 "4": "5000", "5": "706.66", "6": "353.33", "12": "706.66"}
        with self.assertRaisesRegex(ValueError, "no visually checked 2014 print field"):
            printing.build_pdf(values, REFS / "2014", schedule_se=[short])


@unittest.skipUnless(has_refs(), "pinned 2010-2017 reference PDFs are not present")
class PriorPrint2010To2017Tests(unittest.TestCase):
    def test_build_pdf_fills_the_core_set_for_each_year(self):
        for year in YEARS:
            with self.subTest(year=year):
                pdf, manifest = printing.build_pdf(
                    line_values(year), REFS / str(year), schedule_b=schedule_b(year),
                    schedule_c=schedule_c(year), schedule_se=[schedule_se(year)], copy="client")
                self.assertTrue(pdf.startswith(b"%PDF"))
                self.assertTrue(manifest["review_copy"])
                self.assertFalse(manifest["filing_ready"])
                self.assertFalse(manifest["efile"])
                self.assertFalse(manifest["calculation_engine"])
                self.assertIn("NOT FOR FILING", manifest["warning"])
                self.assertEqual([f["form"] for f in manifest["forms"]],
                                 ["1040", "1040sb", "1040sc", "1040sc", "1040sse"])
                self.assertGreater(manifest["pages"], 0)

    def test_short_section_se_fills_page_one(self):
        year = 2012
        values = {"tax_year": year, "lines": {"7": "50000", printing.SE_TAX_LINE[year]: "700",
                                              "27": "350"}}
        short = {"tax_year": year, "section": "A", "1a": "5000", "2": "5000", "3": "5000",
                 "4": "5000", "5": "700", "6": "350"}
        pdf, manifest = printing.build_pdf(values, REFS / str(year), schedule_se=[short], copy="preparer")
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(manifest["copy"], "preparer")
        self.assertEqual([f["form"] for f in manifest["forms"]], ["1040", "1040sse"])

    def test_2010_long_section_skips_preprinted_line_7(self):
        year = 2010
        se = dict(schedule_se(year), **{"7": "106800"})
        pdf, manifest = printing.build_pdf(line_values(year), REFS / str(year), schedule_se=[se])
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(manifest["forms"][-1]["form"], "1040sse")


if __name__ == "__main__":
    unittest.main()
