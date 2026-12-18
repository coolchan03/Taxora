"""Schedule A (Form 990) Part II (taxora/form990_sched_a_part2.py). Source: f990sa--2025.pdf and the
i990sa--2025.pdf Line 5 example (2% limit $12,000, total excess $127,000)."""
import unittest
from decimal import Decimal as D

from taxora.form990_sched_a_part2 import YEARS, part2


def yr(**kw):
    out = {y: "0" for y in YEARS}
    out.update({int(k[1:]): v for k, v in kw.items()})
    return out


def run(**kw):
    a = dict(lines_1_2_3={"1": yr(), "2": yr(), "3": yr()},
             lines_8_9_10={"8": yr(), "9": yr(), "10": yr()}, donors=[], line12="0",
             first_five_years=False, line15_prior_percentage="0",
             meets_10_percent_facts_2025=False, meets_10_percent_facts_2024=False,
             reviewed=True)
    a.update(kw)
    return part2(**a)


class Part2Tests(unittest.TestCase):
    def donors(self):
        # The instructions' example: 2% = 12,000.
        return [
            {"name": "XYZ Foundation", "exempt_from_2_percent": False,
             "years": {2021: "0", 2022: "0", 2023: "59000.00", 2024: "3000.00", 2025: "18000.00"}},
            {"name": "Banana Office Supply", "exempt_from_2_percent": False,
             "years": {2021: "12000.00", 2022: "0", 2023: "0", 2024: "3000.00", 2025: "1000.00"}},
            {"name": "Plum Corporation", "exempt_from_2_percent": False,
             "years": {2021: "0", 2022: "0", 2023: "15000.00", 2024: "15000.00", 2025: "0"}},
            {"name": "John Smith", "exempt_from_2_percent": False,
             "years": {2021: "5000.00", 2022: "5000.00", 2023: "5000.00", 2024: "1000.00",
                       2025: "0"}},
            {"name": "Sue Adams", "exempt_from_2_percent": False,
             "years": {2021: "0", 2022: "10000.00", 2023: "0", 2024: "10000.00", 2025: "10000.00"}},
            {"name": "Raisin Trade Association", "exempt_from_2_percent": False,
             "years": {2021: "0", 2022: "0", 2023: "20000.00", 2024: "7000.00", 2025: "0"}},
        ]

    def test_instruction_example_line_5(self):
        # Total support 600,000 -> 2% = 12,000 (the instructions' assumption). Excess 127,000.
        r = run(lines_1_2_3={"1": yr(y2023="600000.00"), "2": yr(), "3": yr()},
                donors=self.donors())
        self.assertEqual(r["2_percent_limit"], D("12000.00"))
        self.assertEqual(r["5"], D("127000.00"))
        self.assertEqual(r["6"], D("473000.00"))

    def test_percentage_and_tests(self):
        # Line 1 = 100,000 gifts of which donor X gives 30,000 in 2025 (2% of 110,000 = 2,200).
        # Line 11 = 110,000 (10,000 investment income); excess 27,800; 6 = 72,200;
        # 14 = 72,200 / 110,000 = 65.636...% -> 65.64%; 16a.
        r = run(lines_1_2_3={"1": yr(y2025="100000.00"), "2": yr(), "3": yr()},
                lines_8_9_10={"8": yr(y2025="10000.00"), "9": yr(), "10": yr()},
                donors=[{"name": "X", "exempt_from_2_percent": False,
                         "years": {2021: "0", 2022: "0", 2023: "0", 2024: "0", 2025: "30000.00"}}])
        self.assertEqual((r["5"], r["6"], r["14"]), (D("27800.00"), D("72200.00"), D("65.64")))
        self.assertIn("16a", r["status"])

    def test_33_33_is_below_a_third(self):
        # 6 / 11 = 1/3 -> 33.33% rounded, which is below 100/3, so 16a fails.
        r = run(lines_1_2_3={"1": yr(y2025="100.00"), "2": yr(), "3": yr()},
                lines_8_9_10={"8": yr(y2025="200.00"), "9": yr(), "10": yr()})
        self.assertEqual(r["14"], D("33.33"))
        self.assertIn("line 18", r["status"])

    def test_prior_year_and_facts_and_circumstances(self):
        base = dict(lines_1_2_3={"1": yr(y2025="15.00"), "2": yr(), "3": yr()},
                    lines_8_9_10={"8": yr(y2025="85.00"), "9": yr(), "10": yr()})
        r = run(**base, line15_prior_percentage="40.00")
        self.assertIn("16b", r["status"])
        r = run(**base, meets_10_percent_facts_2025=True)
        self.assertIn("17a", r["status"])
        r = run(**base, line15_prior_percentage="12.00", meets_10_percent_facts_2024=True)
        self.assertIn("17b", r["status"])

    def test_exempt_donor_has_no_2_percent_excess(self):
        r = run(lines_1_2_3={"1": yr(y2025="1000.00"), "2": yr(), "3": yr()},
                donors=[{"name": "Univ", "exempt_from_2_percent": True,
                         "years": yr(y2025="900.00")}])
        self.assertEqual(r["5"], D("0.00"))

    def test_first_five_years_stops(self):
        r = run(first_five_years=True, lines_1_2_3={"1": yr(y2025="100.00"), "2": yr(), "3": yr()})
        self.assertNotIn("14", r)
        self.assertIn("first five years", r["status"])

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 11"):
            run()
        with self.assertRaisesRegex(ValueError, "more than line 1"):
            run(lines_1_2_3={"1": yr(y2025="100.00"), "2": yr(), "3": yr()},
                donors=[{"name": "X", "exempt_from_2_percent": False, "years": yr(y2025="200.00")}])
        with self.assertRaisesRegex(ValueError, "2% limitation"):
            run(lines_1_2_3={"1": yr(y2025="100.00"), "2": yr(), "3": yr()},
                donors=[{"name": "X", "years": yr(y2025="50.00")}])
        with self.assertRaises(ValueError):
            run(lines_1_2_3={"1": {2021: "1"}, "2": yr(), "3": yr()})
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()
