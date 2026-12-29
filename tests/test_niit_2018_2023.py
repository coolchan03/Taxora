"""Form 8960 (Net Investment Income Tax) for tax years 2018-2023.

Sources (pinned, data/irs-2018-2023-niit-pdf-sha256.json): f8960--YYYY.pdf and
i8960--YYYY.pdf from https://www.irs.gov/pub/irs-prior/ for each year 2018-2023.
"""
import hashlib
import json
import re
import unittest
from pathlib import Path

from taxora.niit_8960 import (
    LINE_CANDIDATE,
    NiitError,
    form8960,
    net_investment_income_tax,
    schedule_line,
)

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "irs-2018-2023-niit-pdf-sha256.json"
YEARS = (2018, 2019, 2020, 2021, 2022, 2023)
EXPECTED_LINE = {
    2018: "schedule4.62",
    2019: "schedule2.8",
    2020: "schedule2.8",
    2021: "schedule2.12",
    2022: "schedule2.12",
    2023: "schedule2.12",
}


class PinTests(unittest.TestCase):
    def test_manifest_pins_form_and_instructions_for_each_year(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(data["archive"], "federal/irs/2018-2023")
        records = {item["file"]: item for item in data["files"]}
        self.assertEqual(len(records), 12)
        for year in YEARS:
            for stem in ("f8960", "i8960"):
                name = f"{stem}--{year}.pdf"
                self.assertIn(name, records)
                record = records[name]
                self.assertEqual(record["url"],
                                 f"https://www.irs.gov/pub/irs-prior/{name}")
                self.assertIsInstance(record["bytes"], int)
                self.assertGreater(record["bytes"], 0)
                self.assertRegex(record["sha256"], r"^[0-9a-f]{64}$")
                # Verify the archived local copy when it is present (references are gitignored).
                local = ROOT / "references" / "federal" / "irs" / str(year) / name
                if local.is_file():
                    raw = local.read_bytes()
                    self.assertEqual(len(raw), record["bytes"], name)
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), record["sha256"], name)
        for name in records:
            self.assertTrue(re.fullmatch(r"[fi]8960--20(18|19|20|21|22|23)\.pdf", name), name)

    def test_every_pinned_line_is_official_irs(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        for record in data["files"]:
            self.assertTrue(record["url"].startswith("https://www.irs.gov/"), record["file"])


class ThresholdTests(unittest.TestCase):
    def test_each_year_uses_the_line_14_threshold_table(self):
        for year in YEARS:
            with self.subTest(year=year):
                # Threshold boundaries from the line 14 table in each year's instructions:
                # single/HOH $200,000; MFJ/QSS $250,000; MFS $125,000.
                self.assertEqual(net_investment_income_tax(
                    "50000.00", "200000.00", "single", year=year), "0.00")
                self.assertEqual(net_investment_income_tax(
                    "50000.00", "200001.00", "single", year=year), "0.04")
                self.assertEqual(net_investment_income_tax(
                    "50000.00", "200100.00", "hoh", year=year), "3.80")
                self.assertEqual(net_investment_income_tax(
                    "50000.00", "250000.00", "mfj", year=year), "0.00")
                self.assertEqual(net_investment_income_tax(
                    "50000.00", "250100.00", "mfj", year=year), "3.80")
                self.assertEqual(net_investment_income_tax(
                    "50000.00", "250100.00", "qss", year=year), "3.80")
                self.assertEqual(net_investment_income_tax(
                    "50000.00", "125000.00", "mfs", year=year), "0.00")
                self.assertEqual(net_investment_income_tax(
                    "50000.00", "125100.00", "mfs", year=year), "3.80")

    def test_nii_limits_tax_when_smaller_than_magi_excess(self):
        # line 15 = 230,000 - 200,000 = 30,000; line 16 = min(10,000, 30,000); 3.8% = 380.00
        for year in YEARS:
            self.assertEqual(net_investment_income_tax(
                "10000.00", "230000.00", "single", year=year), "380.00")


class LineFlowTests(unittest.TestCase):
    def test_line_17_goes_to_each_years_own_return_line(self):
        # 2018 Schedule 4 line 62; 2019-2020 Schedule 2 line 8; 2021-2023 Schedule 2 line 12.
        for year in YEARS:
            with self.subTest(year=year):
                result = form8960("single", year=year, **{"1": "50000", "agi": "230000"})
                self.assertEqual(result["line_candidates"], {EXPECTED_LINE[year]: "1140.00"})
                self.assertEqual(schedule_line(year), EXPECTED_LINE[year])

    def test_later_years_keep_their_lines(self):
        self.assertEqual(schedule_line(2024), "schedule2.12")
        self.assertEqual(schedule_line(2025), "schedule2.12")
        self.assertEqual(schedule_line(2026), "schedule2.6")
        self.assertEqual(LINE_CANDIDATE[2018], "schedule4.62")

    def test_unsupported_years_are_refused(self):
        for year in (2017, 2027, "2020", 2020.0, True, None):
            with self.subTest(year=year):
                with self.assertRaises(NiitError):
                    schedule_line(year)
                with self.assertRaises(NiitError):
                    net_investment_income_tax("1.00", "300000.00", "single", year=year)


class FullFormTests(unittest.TestCase):
    ENTRIES = {"1": "4000", "2": "6000", "4a": "12000", "4b": "-2000", "5a": "30000",
               "5b": "-5000", "9a": "1000", "9b": "1500", "agi": "205000",
               "form2555_42": "20000", "form2555_44": "3000", "magi_cfc_pfic": "500"}

    def test_full_form_and_magi_worksheet_for_2018_and_2023(self):
        for year in (2018, 2023):
            with self.subTest(year=year):
                result = form8960("single", year=year, **self.ENTRIES)
                lines = result["lines"]
                # Part I: 4c = 10,000; 5d = 25,000; 8 = 4,000 + 6,000 + 10,000 + 25,000 = 45,000.
                # Part II: 9d = 2,500; 11 = 2,500. Line 12 = 42,500.
                self.assertEqual((lines["4c"], lines["5d"], lines["8"], lines["9d"], lines["11"],
                                  lines["12"]),
                                 ("10000.00", "25000.00", "45000.00", "2500.00", "2500.00",
                                  "42500.00"))
                # MAGI (Line 13 worksheet): 205,000 + (20,000 - 3,000) + 500 = 222,500.
                # Line 15 = 222,500 - 200,000 = 22,500; line 16 = min(42,500, 22,500);
                # line 17 = 22,500 x 3.8% = 855.00.
                self.assertEqual((lines["13"], lines["14"], lines["15"], lines["16"], lines["17"]),
                                 ("222500.00", "200000.00", "22500.00", "22500.00", "855.00"))
                self.assertEqual(result["line_candidates"], {EXPECTED_LINE[year]: "855.00"})

    def test_full_form_net_loss_floors_line_12_in_prior_years(self):
        for year in (2018, 2020, 2023):
            with self.subTest(year=year):
                lines = form8960("mfj", year=year, **{"5a": "-3000", "9a": "500",
                                                      "agi": "400000"})["lines"]
                self.assertEqual((lines["8"], lines["12"], lines["17"]),
                                 ("-3000.00", "0.00", "0.00"))

    def test_invalid_entries_still_refuse_with_year(self):
        for year in (2018, 2023):
            with self.subTest(year=year):
                with self.assertRaises(NiitError):
                    form8960("mfj", year=year, **{"1": "-1"})
                with self.assertRaises(NiitError):
                    form8960("mfj", year=year, **{"form2555_42": "1", "form2555_44": "2"})
                with self.assertRaises(NiitError):
                    form8960("widow", year=year, **{"1": "1"})


class ExistingBehaviourTests(unittest.TestCase):
    def test_default_year_remains_2025(self):
        self.assertEqual(net_investment_income_tax("50000.00", "230000.00", "single"), "1140.00")
        result = form8960("single", **{"1": "50000", "agi": "230000"})
        self.assertEqual(result["line_candidates"], {"schedule2.12": "1140.00"})


if __name__ == "__main__":
    unittest.main()
