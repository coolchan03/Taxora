"""Schedule D Tax Worksheet, tax years 2018-2021, hand-checked line by line.

Sources (pinned in data/irs-2018-2023-pdf-sha256.json):
- 2018 Instructions for Schedule D, i1040sd--2018.pdf, PDF pages 19-20 (worksheet D-16/D-17).
  The 2018 worksheet uses lines 18a, 18b and 18c instead of lines 18-20 and ends at line 45:
  line 42 is the tax on line 19, line 43 adds lines 29, 32, 38, 41 and 42, line 44 is the tax on
  line 1 and line 45 is the smaller of lines 43 and 44.
- 2019 Instructions for Schedule D, i1040sd--2019.pdf, pages 16-17.
- 2020 Instructions for Schedule D, i1040sd--2020.pdf, pages 16-17.
- 2021 Instructions for Schedule D, i1040sd--2021.pdf, pages 16-17.
Tax on the ordinary lines (2018: 42 and 44; 2019-2021: 44 and 46) is the year's own Tax
Table / Tax Computation Worksheet in taxora.prior_years.engine.tax.
"""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.individual_payroll import WorkpaperError, cents
from taxora.prior_years import engine
from taxora.prior_years.engine import PriorYearError
from taxora.schedule_d_tax_worksheet import SD_SOURCE_SHA256, THRESHOLDS, schedule_d_tax

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "irs-2018-2023-pdf-sha256.json"


def ws(t, q, d15, d16, d18, d19, s="single", **kw):
    return schedule_d_tax(cents(t), cents(q), cents(d15), cents(d16), cents(d18), cents(d19),
                          s, **{k: cents(v) for k, v in kw.items() if k not in ("tax_year", "force", "rate_schedules")},
                          **{k: v for k, v in kw.items() if k in ("tax_year", "force", "rate_schedules")})


def ordinary(year, status, amount):
    return engine.cents(engine.tax(year, status, engine.money(amount)))


class Pins(unittest.TestCase):
    def test_2018_2021_instruction_pins_match_manifest(self):
        records = {item["file"]: item for item in json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]}
        for year in (2018, 2019, 2020, 2021):
            name = f"i1040sd--{year}.pdf"
            self.assertIn(name, records)
            record = records[name]
            self.assertEqual(record["sha256"], SD_SOURCE_SHA256[year])
            self.assertEqual(record["url"], f"https://www.irs.gov/pub/irs-prior/{name}")
            self.assertRegex(record["sha256"], r"^[0-9a-f]{64}$")

    def test_thresholds_are_printed_values(self):
        # 2018: line 15 / line 18b / line 24 in cents.
        self.assertEqual(THRESHOLDS[2018][0]["single"], 3860000)
        self.assertEqual(THRESHOLDS[2018][1]["mfj"], 31500000)
        self.assertEqual(THRESHOLDS[2018][2]["mfs"], 23950000)
        self.assertEqual(THRESHOLDS[2019][0]["hoh"], 5275000)
        self.assertEqual(THRESHOLDS[2019][1]["hoh"], 16070000)
        self.assertEqual(THRESHOLDS[2020][2]["hoh"], 46905000)
        self.assertEqual(THRESHOLDS[2021][0]["hoh"], 5410000)
        self.assertEqual(THRESHOLDS[2021][1]["hoh"], 16490000)


class WorstCase2018(unittest.TestCase):
    def test_all_rate_buckets_and_2018_layout(self):
        # 1 700,000; 7 200,000; 9 200,000; 10 200,000; 11 80,000; 13 120,000; 14 580,000;
        # 15 38,600; 16 38,600; 17 38,600; 18a 500,000; 18b 157,500; 18c 157,500; 19 500,000;
        # 20 0; 21 120,000; 24 425,800; 25 425,800; 26 500,000; 27 0; 28 0; 30 0;
        # 31 120,000 (20% 24,000); 33 30,000; 34 700,000; 36 0; 37 30,000 (25% 7,500);
        # 39 650,000; 40 50,000 (28% 14,000); 42 tax on 500,000 = 150,689.50;
        # 43 = 24,000 + 7,500 + 14,000 + 150,689.50 = 196,189.50; 44 tax on 700,000 = 224,689.50.
        tax, w = ws("700000", "0", "200000", "200000", "50000", "30000", tax_year=2018)
        l = w["line_candidates"]
        self.assertEqual(w["layout"], "2018 (lines 18a-18c, 45-line worksheet)")
        self.assertEqual((l["18a"], l["18b"], l["18c"], l["19"], l["20"]),
                         ("500000.00", "157500.00", "157500.00", "500000.00", "0.00"))
        self.assertEqual((l["24"], l["26"], l["31"], l["33"], l["37"], l["40"]),
                         ("425800.00", "500000.00", "120000.00", "30000.00", "30000.00", "50000.00"))
        self.assertEqual((l["32"], l["38"], l["41"], l["43"]),
                         ("24000.00", "7500.00", "14000.00", "196189.50"))
        self.assertEqual((l["42"], l["44"], l["45"]), ("150689.50", "224689.50", "196189.50"))
        self.assertNotIn("47", l)
        self.assertEqual(w["skipped_lines"], [])
        self.assertEqual(tax, cents("196189.50"))

    def test_all_zero_rate_skips_2018_lines_21_to_41(self):
        # MFJ taxable 60,000 with 20,000 of 28% gain: 1 = 16 = 60,000, so lines 21-41 skip.
        # 18a 60,000; 18b 60,000; 18c 60,000; 19 60,000; 20 0; 42 = tax on 60,000 = 6,822.00.
        tax, w = ws("60000", "0", "20000", "20000", "20000", "0", "mfj", tax_year=2018)
        l = w["line_candidates"]
        self.assertEqual(w["skipped_lines"], [str(k) for k in range(21, 42)])
        self.assertEqual((l["19"], l["20"], l["42"], l["43"], l["44"]),
                         ("60000.00", "0.00", "6822.00", "6822.00", "6822.00"))
        self.assertEqual(tax, cents("6822.00"))


class Years2019To2021(unittest.TestCase):
    def test_all_rate_buckets_use_each_years_thresholds(self):
        # 1 700,000; 7 200,000; 9 200,000; 10 200,000; 11 80,000; 13 120,000; 14 580,000;
        # 15/19/26 = that year's printed thresholds; 18 500,000; 19 = line 19 threshold;
        # 20 = line 19 threshold; 21 500,000; 22 0; 30 0; 31 0; 33 120,000 (20% 24,000);
        # 35 30,000; 37 700,000; 38 0; 39 30,000 (25% 7,500); 41 650,000; 42 50,000 (28% 14,000);
        # 44 = tax on 500,000; 45 = 24,000 + 7,500 + 14,000 + tax on 500,000; 46 tax on 700,000.
        expected = {
            2019: ("39375.00", "160725.00", "434550.00", "150193.50", "195693.50", "223987.50"),
            2020: ("40000.00", "163300.00", "441450.00", "149795.00", "195295.00", "223427.00"),
            2021: ("40400.00", "164925.00", "445850.00", "149544.25", "195044.25", "223072.25"),
        }
        for year, (l15, l19, l26, l44, l45, l46) in expected.items():
            with self.subTest(year=year):
                tax, w = ws("700000", "0", "200000", "200000", "50000", "30000", tax_year=year)
                l = w["line_candidates"]
                self.assertEqual((l["15"], l["19"], l["26"]), (l15, l19, l26))
                self.assertEqual((l["31"], l["33"], l["38"], l["40"], l["42"], l["43"]),
                                 ("0.00", "120000.00", "0.00", "7500.00", "50000.00", "14000.00"))
                self.assertEqual((l["32"], l["34"], l["44"], l["45"], l["46"], l["47"]),
                                 ("0.00", "24000.00", l44, l45, l46, l45))
                self.assertEqual(tax, cents(l45))
                self.assertNotIn("18a", l)

    def test_fifteen_and_twenty_eight_percent_buckets_2021(self):
        # 2021 single: 1 300,000; 7 100,000; 9 100,000; 10 100,000; 11 10,000; 13 90,000;
        # 14 210,000; 15 40,400; 16 40,400; 17 40,400; 18 200,000; 19 164,925; 20 164,925;
        # 21 200,000; 22 0; 23 90,000; 24 0; 25 90,000; 26 445,850; 27 300,000; 28 200,000;
        # 29 100,000; 30 90,000 (15% 13,500); 31 90,000; 32 90,000; 33 0; 41 290,000;
        # 42 10,000 (28% 2,800); 44 tax on 200,000 = 44,827.00; 45 = 61,127.00.
        tax, w = ws("300000", "0", "100000", "100000", "10000", "0", tax_year=2021)
        l = w["line_candidates"]
        self.assertEqual((l["30"], l["31"], l["32"], l["41"], l["42"], l["43"]),
                         ("90000.00", "13500.00", "90000.00", "290000.00", "10000.00", "2800.00"))
        self.assertEqual((l["44"], l["45"], l["46"]), ("44827.00", "61127.00", "79544.25"))
        self.assertEqual(tax, cents("61127.00"))

    def test_all_zero_rate_skips_23_to_43(self):
        expected = {2019: "6815.00", 2020: "6808.00", 2021: "6805.00"}
        for year, amount in expected.items():
            with self.subTest(year=year):
                tax, w = ws("60000", "0", "20000", "20000", "20000", "0", "mfj", tax_year=year)
                self.assertEqual(w["skipped_lines"], [str(k) for k in range(23, 44)])
                self.assertEqual(w["line_candidates"]["47"], amount)
                self.assertEqual(tax, cents(amount))


class Refusals(unittest.TestCase):
    def test_years_outside_2018_to_2025_refused(self):
        for year in (2017, 2026):
            with self.assertRaises(WorkpaperError):
                ws("700000", "0", "200000", "200000", "50000", "30000", tax_year=year)

    def test_rate_schedules_refused_for_prior_years(self):
        with self.assertRaisesRegex(WorkpaperError, "rate_schedules"):
            ws("700000", "0", "200000", "200000", "50000", "30000", tax_year=2018,
               rate_schedules=True)

    def test_form_2555_and_negative_inputs_refused(self):
        with self.assertRaises(WorkpaperError):
            schedule_d_tax(100, 0, 100, 100, 1, 0, "single", form_2555=True, tax_year=2019)
        with self.assertRaises(WorkpaperError):
            ws("90000", "0", "30000", "30000", "20000", "20000", tax_year=2018)


class PriorYearEngineWiring(unittest.TestCase):
    def test_2018_to_2021_form1040_uses_worksheet(self):
        # Form 1040 core 2018-2021: wages 200,000 plus a 500,000 capital gain on that year's
        # Form 1040 line (2018: Schedule 1 line 13; 2019: Form 1040 line 6; 2020-2021:
        # Form 1040 line 7) gives 700,000 of income less that year's single standard
        # deduction: 688,000 (2018), 687,800 (2019), 687,600 (2020), 687,450 (2021).
        # Schedule D lines 15/16 are 200,000 and lines 18/19 are 50,000/30,000.
        expected_taxable = {2018: "688000", 2019: "687800", 2020: "687600", 2021: "687450"}
        for year in (2018, 2019, 2020, 2021):
            with self.subTest(year=year):
                if year == 2018:
                    inputs = dict(lines={"1": "200000"}, schedules={1: {"13": "500000"}})
                elif year == 2019:
                    inputs = dict(lines={"1": "200000", "6": "500000"})
                else:
                    inputs = dict(lines={"1": "200000", "7": "500000"})
                result = engine.form1040(
                    year, "single", **inputs,
                    schedule_d={"line_15": "200000", "line_16": "200000", "line_18": "50000",
                                "line_19": "30000", "line_18_or_19_positive": True})
                roles = engine.data_for(year)["roles"]
                taxable = result["lines"][roles["taxable"]]
                self.assertEqual(taxable, engine.money(expected_taxable[year]))
                expected, trace = schedule_d_tax(
                    int(taxable * 100), 0, 20000000, 20000000, 5000000, 3000000, "single",
                    tax_year=year)
                self.assertEqual(result["lines"][roles["tax"]], engine.cents(
                    Decimal(expected) / Decimal(100)))
                self.assertEqual(result["schedule_d_tax_worksheet"]["method"],
                                 "schedule_d_tax_worksheet")
                self.assertEqual(result["schedule_d_tax_worksheet"]["source"],
                                 f"https://www.irs.gov/pub/irs-prior/i1040sd--{year}.pdf")

    def test_missing_schedule_d_lines_refused(self):
        with self.assertRaisesRegex(PriorYearError, "needs Schedule D lines 15, 16, 18 and 19"):
            engine.form1040(2019, "single", lines={"1": "200000", "6": "500000"},
                            schedule_d={"line_15": "200000", "line_18_or_19_positive": True})

    def test_2023_still_refuses_worksheet_path(self):
        with self.assertRaises(PriorYearError):
            engine.form1040(2023, "single", lines={"1": "200000"},
                            schedule_d={"net_capital_gain": "1", "line_18_or_19_positive": True})


if __name__ == "__main__":
    unittest.main()
