"""Schedule J (Form 1040) 2025 Schedule D Tax Worksheet path, years 2022-2025."""
import unittest

from taxora.diagnostics import DiagnosticError
from taxora.individual_payroll import WorkpaperError, cents
from taxora.individual_regular_tax import ordinary_tax
from taxora.schedule_d_tax_worksheet import THRESHOLDS, schedule_d_tax
from taxora.schedule_j_1040 import schedule_j


def facts(**overrides):
    base = dict(qualified_dividends="0", schedule_d_15="0", schedule_d_16="0",
                schedule_d_18="0", schedule_d_19="0", form_4952_4g="0", form_4952_4e="0",
                form_2555=False)
    base.update(overrides)
    return base


def all_facts(by_year=None):
    by_year = by_year or {}
    return {year: facts(**by_year.get(year, {})) for year in (2022, 2023, 2024, 2025)}


def run(**kw):
    args = dict(filing_status="single", line1="100000", line2a="0", line2b="0", line2c="0",
                line5="0", line9="0", line13="0", line19="0", line20="0", line21="0",
                reviewed=True)
    args.update(kw)
    return schedule_j(**args)


class ScheduleJWorksheetPath(unittest.TestCase):
    def test_zero_line_2b_keeps_rate_schedule_path(self):
        r = run(line1="100000", line2a="30000")
        self.assertEqual(r["method"], "printed 2022-2025 tax rate schedules")
        self.assertNotIn("sdtw", r)
        self.assertNotIn("schedule_d_tax_worksheet_required", r)
        self.assertNotIn("review_note", r)

    def test_one_third_allocation_and_base_year_rate_schedules(self):
        # Single, line1 130,000; line2a 30,000; line2b 6,000; line2c 3,000.
        # line6 10,000; one third of 2b = 2,000; one third of 2c = 1,000.
        # 2022: line7 20,000, taxable 20,000 with 2,000 gain and 1,000 1250 gain.
        #   SDTW line 21 19,000, line 22 1,000 zero-rate, line 45 = 2022 rate tax on 19,000
        #   = 1,027.50 + 12% x 8,725 = 2,074.50; line 46 = 2,194.50; line 47 = 2,074.50.
        # 2023: line11 30,000, line21 29,000, zero-rate 1,000;
        #   rate tax on 29,000 = 1,100 + 12% x 18,000 = 3,260.00.
        # 2024: line15 40,000, line21 39,000, zero-rate 1,000;
        #   rate tax on 39,000 = 1,160 + 12% x 27,400 = 4,448.00.
        # 2025: line3 100,000 with zero 2025 Schedule D facts -> 2025 rate tax 16,914.00.
        r = run(line1="130000", line2a="30000", line2b="6000", line2c="3000",
                line5="10000", line9="20000", line13="30000", year_facts=all_facts())
        self.assertEqual((r["line6"], r["line7"], r["line8"]),
                         ("10000.00", "20000.00", "2074.50"))
        self.assertEqual((r["line11"], r["line12"]), ("30000.00", "3260.00"))
        self.assertEqual((r["line15"], r["line16"]), ("40000.00", "4448.00"))
        self.assertEqual(r["line4"], "16914.00")
        self.assertEqual(r["line17"], "26696.50")
        self.assertEqual(r["line23"], "26696.50")
        self.assertEqual(r["line2b"], "6000.00")
        self.assertTrue(r["schedule_d_tax_worksheet_required"])
        self.assertIn("Schedule D Tax Worksheet", r["method"])
        self.assertEqual(sorted(r["sdtw"]), ["2022", "2023", "2024"])
        for year in ("2022", "2023", "2024"):
            self.assertEqual(r["sdtw"][year]["line44_trace"]["method"], "tax_rate_schedule")
            self.assertTrue(r["sdtw"][year]["forced"])
            self.assertTrue(r["sdtw"][year]["rate_schedules"])
        self.assertEqual(r["sdtw"]["2022"]["line_candidates"]["44"], "2074.50")
        self.assertEqual(r["sdtw"]["2023"]["line_candidates"]["44"], "3260.00")
        self.assertEqual(r["sdtw"]["2024"]["line_candidates"]["44"], "4448.00")

    def test_2025_line_4_uses_form_1040_worksheet_when_2025_facts_trigger_it(self):
        # 2025 line 3 = 300,000 - 30,000 = 270,000. 2025 facts have 10,000 net gain
        # and 10,000 of 28% gain, so the 2025 Schedule D Tax Worksheet applies.
        year_facts = all_facts({2025: dict(schedule_d_15="10000", schedule_d_16="10000",
                                           schedule_d_18="10000")})
        r = run(line1="300000", line2a="30000", line2b="3000", line2c="0",
                year_facts=year_facts)
        expected, trace = schedule_d_tax(cents("270000"), 0, cents("10000"), cents("10000"),
                                         cents("10000"), 0, "single", tax_year=2025, force=True)
        self.assertEqual(r["line4"], f"{expected / 100:.2f}")
        self.assertIn("2025", r["sdtw"])
        self.assertFalse(r["sdtw"]["2025"]["rate_schedules"])
        self.assertTrue(r["sdtw"]["2025"]["forced"])
        self.assertEqual(r["sdtw"]["2025"]["line44_trace"]["method"],
                         trace["line44_trace"]["method"])
        self.assertNotEqual(r["line4"], "64047.25")  # 2025 rate tax on 270,000 single

    def test_2025_line_4_uses_rate_schedule_when_facts_do_not_trigger(self):
        year_facts = all_facts({2025: dict(qualified_dividends="0")})
        r = run(line1="300000", line2a="30000", line2b="3000",
                year_facts=year_facts)
        self.assertEqual(r["line3"], "270000.00")
        self.assertEqual(r["line4"], "64047.25")
        self.assertNotIn("2025", r["sdtw"])

    def test_2025_line_4_refuses_form_2555_even_when_not_triggered(self):
        year_facts = all_facts({2025: dict(form_2555=True)})
        with self.assertRaises(DiagnosticError):
            run(line1="300000", line2a="30000", line2b="3000", year_facts=year_facts)

    def test_missing_or_incomplete_facts_refused(self):
        with self.assertRaises(DiagnosticError):
            run(line1="100000", line2a="30000", line2b="5000", line2c="2000")
        with self.assertRaises(DiagnosticError):
            run(line1="100000", line2a="30000", line2b="5000", year_facts={2022: facts()})
        bad = all_facts()
        del bad[2024]["schedule_d_19"]
        with self.assertRaises(DiagnosticError):
            run(line1="100000", line2a="30000", line2b="5000", year_facts=bad)
        bad = all_facts()
        bad[2023]["extra"] = "1"
        with self.assertRaises(DiagnosticError):
            run(line1="100000", line2a="30000", line2b="5000", year_facts=bad)

    def test_string_year_keys_are_accepted(self):
        r = run(line1="130000", line2a="30000", line2b="6000", line2c="3000",
                line5="10000", line9="20000", line13="30000",
                year_facts={str(y): facts() for y in (2022, 2023, 2024, 2025)})
        self.assertEqual(r["line17"], "26696.50")


class ScheduleDWorksheetYears(unittest.TestCase):
    def test_thresholds_match_printed_2022_and_2023_worksheets(self):
        self.assertEqual(THRESHOLDS[2022][0], {"single": 4167500, "mfs": 4167500,
                                               "mfj": 8335000, "qss": 8335000, "hoh": 5580000})
        self.assertEqual(THRESHOLDS[2022][1], {"single": 17005000, "mfs": 17005000,
                                               "mfj": 34010000, "qss": 34010000, "hoh": 17005000})
        self.assertEqual(THRESHOLDS[2022][2], {"single": 45975000, "mfs": 25860000,
                                               "mfj": 51720000, "qss": 51720000, "hoh": 48850000})
        self.assertEqual(THRESHOLDS[2023][0], {"single": 4462500, "mfs": 4462500,
                                               "mfj": 8925000, "qss": 8925000, "hoh": 5975000})
        self.assertEqual(THRESHOLDS[2023][1], {"single": 18210000, "mfs": 18210000,
                                               "mfj": 36420000, "qss": 36420000, "hoh": 18210000})
        self.assertEqual(THRESHOLDS[2023][2], {"single": 49230000, "mfs": 27690000,
                                               "mfj": 55385000, "qss": 55385000, "hoh": 52305000})

    def test_2022_worksheet_uses_line_15_83_350_for_joint(self):
        # MFJ taxable 100,000; net gain 100,000; 28% gain 10,000; no 1250 gain.
        # line 15 = 83,350; 17 = 10,000; 22 = 73,350 zero-rate; 30 = 16,650 (15% 2,497.50);
        # 33 = 0; 42 = 0 (28% 0); 44 rate tax on 10,000 = 1,000; 45 = 3,497.50;
        # 46 rate tax on 100,000 = 9,615 + 22% x 16,450 = 13,234.00; 47 = 3,497.50.
        tax, w = schedule_d_tax(10000000, 0, 10000000, 10000000, 1000000, 0, "mfj",
                                tax_year=2022, rate_schedules=True)
        l = w["line_candidates"]
        self.assertEqual((l["15"], l["22"], l["30"], l["44"], l["45"], l["46"]),
                         ("83350.00", "73350.00", "16650.00", "1000.00", "3497.50", "13234.00"))
        self.assertEqual(tax, 349750)
        self.assertEqual(w["line44_trace"]["method"], "tax_rate_schedule")

    def test_2022_default_ordinary_tax_uses_prior_year_table(self):
        due, trace = ordinary_tax(cents("50000"), "single", 2022)
        self.assertEqual(due, 662300)  # 2022 Tax Table on 50,000 single
        self.assertEqual(trace["method"], "prior_year_tax_table_or_computation_worksheet")
        due, trace = ordinary_tax(cents("150000"), "single", 2022)
        self.assertEqual(due, 2983550)  # 2022 computation worksheet: 29,835.50
        due, trace = ordinary_tax(cents("100000"), "mfj", 2023)
        self.assertEqual(due, 1261500)  # 2023 computation worksheet: 12,615.00

    def test_default_and_rate_schedule_modes_differ_under_100k(self):
        # 2024 single taxable 40,000 with 10,000 net gain: line 21 = 30,000, zero-rate 10,000.
        # Rate schedule on 30,000 = 1,160 + 12% x 18,400 = 3,368.00.
        # 2024 Tax Table on 30,000 = 3,371.00.
        rate_tax, rate = schedule_d_tax(4000000, 0, 1000000, 1000000, 0, 0, "single",
                                        tax_year=2024, force=True, rate_schedules=True)
        table_tax, table = schedule_d_tax(4000000, 0, 1000000, 1000000, 0, 0, "single",
                                          tax_year=2024, force=True)
        self.assertEqual(rate_tax, 336800)
        self.assertEqual(table_tax, 337100)
        self.assertEqual(rate["line44_trace"]["method"], "tax_rate_schedule")
        self.assertEqual(table["line44_trace"]["method"], "irs_tax_table")

    def test_force_bypasses_trigger_but_keeps_normal_default(self):
        # No 18/19 gain and no 4952 line 4g: normally not required, but forced runs.
        with self.assertRaises(WorkpaperError):
            schedule_d_tax(5000000, 0, 1000000, 1000000, 0, 0, "single", tax_year=2022)
        tax, w = schedule_d_tax(5000000, 0, 1000000, 1000000, 0, 0, "single",
                                tax_year=2022, force=True, rate_schedules=True)
        # line 44 = 2022 rate tax on 40,000 = 4,594.50; line 45 = 5,843.25;
        # line 46 = 2022 rate tax on 50,000 = 6,617.00; line 47 = 5,843.25.
        self.assertEqual(w["line_candidates"]["44"], "4594.50")
        self.assertEqual(w["line_candidates"]["45"], "5843.25")
        self.assertEqual(w["line_candidates"]["46"], "6617.00")
        self.assertEqual(tax, 584325)
        self.assertTrue(w["forced"])
        self.assertEqual(w["line44_trace"]["method"], "tax_rate_schedule")


if __name__ == "__main__":
    unittest.main()
