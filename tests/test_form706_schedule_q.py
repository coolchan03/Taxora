"""Form 706 Schedule Q (taxora/form706_schedule_q.py). Synthetic values, hand-checked.
Source: f706sq--2025.pdf and the Schedule Q worksheet in i706--2025.pdf."""
import unittest
from datetime import date
from decimal import Decimal as D

from taxora.form706_schedule_q import percent_allowed, schedule_q

T = dict(gross_value="1000000.00", death_taxes="0", encumbrances="0", obligations="0",
         marital="0", tentative_taxable_estate="4000000.00", federal_tax="0", state_tax="0",
         foreign_tax="0", other_tax="0", net_federal_tax="500000.00", credit_2012="0",
         credit_prior="0", death_date=date(2023, 3, 1))
X = dict(death_date=date(2025, 3, 1), line21="900000.00", line22="5000000.00", line25="0",
         line26="0", line27="0", line31b="0", line33a="0", line33b="0", line33c="0",
         line33d="0")


def run(t=None, x=None, **kw):
    a = dict(transferors=[t or T], transferee=x or X, section_2013f_adjustments=False,
             reviewed=True)
    a.update(kw)
    return schedule_q(**a)


class PercentTests(unittest.TestCase):
    def test_table(self):
        d = date(2020, 6, 1)
        self.assertEqual(percent_allowed(d, date(2022, 6, 1)), 100)   # exactly 2 years
        self.assertEqual(percent_allowed(d, date(2022, 6, 2)), 80)
        self.assertEqual(percent_allowed(d, date(2026, 6, 1)), 60)
        self.assertEqual(percent_allowed(d, date(2028, 6, 1)), 40)
        self.assertEqual(percent_allowed(d, date(2030, 6, 1)), 20)
        self.assertEqual(percent_allowed(d, date(2030, 6, 2)), 0)
        # transferee died first: within 2 years 100%, later none
        self.assertEqual(percent_allowed(d, date(2018, 6, 1)), 100)
        self.assertEqual(percent_allowed(d, date(2018, 5, 31)), 0)


class ScheduleQTests(unittest.TestCase):
    def test_hand_case(self):
        # Worksheet: line 7 = 1,000,000; 15 = 4,000,000; 19 = 500,000; 20 = 1,000,000/4,000,000 x
        # 500,000 = 125,000. Transferee: 24 = 5,000,000 - 1,000,000 = 4,000,000; 30 = 0; 31c =
        # 4,000,000; 32 = 345,800 + 40% x 3,000,000 = 1,545,800; 33e = 0; 34 = 1,545,800;
        # 35 = 900,000 - 1,545,800 < 0 -> refused, so lower the tax before credit: line 21 = 2,000,000
        # gives 35 = 454,200; Sched Q line 1 = 454,200; 3 = min(454,200, 125,000) = 125,000;
        # percent (2 years from 3/1/2023 to 3/1/2025 inclusive) = 100%; credit = 125,000.
        x = {**X, "line21": "2000000.00"}
        r = run(x=x)
        w = r["worksheet"]
        self.assertEqual((w["8"], w["24"], w["32"], w["34"], w["35"]),
                         (D("1000000.00"), D("4000000.00"), D("1545800.00"), D("1545800.00"),
                          D("454200.00")))
        c = r["columns"][0]
        self.assertEqual((c["line1"], c["line2"], c["line3"], c["percent"], c["line5"]),
                         (D("454200.00"), D("125000.00"), D("125000.00"), 100, D("125000.00")))
        self.assertEqual(r["line6_to_part2_line14"], D("125000.00"))

    def test_percent_and_marital_charitable_reduction(self):
        # Transferor died 3/1/2020, transferee 3/1/2025: 5 years -> 60%.
        t = {**T, "death_date": date(2020, 3, 1)}
        x = {**X, "line21": "2000000.00", "line25": "100000.00", "line27": "400000.00"}
        r = run(t=t, x=x)
        # 28 = 1,000,000 / (5,000,000 - 100,000) x 400,000 = 81,632.65 (half-up); 29 = 318,367.35;
        # 30 = 100,000 + 0 + 318,367.35 = 418,367.35; 31a = 4,000,000 - 418,367.35 = 3,581,632.65.
        self.assertEqual(r["worksheet"]["28"], D("81632.65"))
        self.assertEqual(r["worksheet"]["31a"], D("3581632.65"))
        self.assertEqual(r["columns"][0]["percent"], 60)

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "2013"):
            run(section_2013f_adjustments=True)
        with self.assertRaises(ValueError):  # imposed more than 2 years after the decedent's death
            run(section_2013f_adjustments=[{"fmv_increase_line1": "1", "fmv_increase_line9": "1", "additional_tax": "1",
                                                "imposed_date": "2027-03-02"}])
        with self.assertRaisesRegex(ValueError, "line 15"):
            run(t={**T, "tentative_taxable_estate": "0"})
        with self.assertRaisesRegex(ValueError, "line 7"):
            run(t={**T, "marital": "1000001.00"})
        with self.assertRaisesRegex(ValueError, "line 35"):
            run()   # line 21 = 900,000 is below the tax on the reduced estate (34)
        with self.assertRaisesRegex(ValueError, "one to three"):
            run(transferors=[])
        with self.assertRaises(ValueError):
            run(t={**T, "gross_value": None})
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()


class Section2013fTests(unittest.TestCase):
    def test_fmv_and_additional_tax(self):
        # Line 1 = 1,000,000 + 200,000; line 9 = 4,000,000 + 300,000; line 10 = 80,000; line 15 = 4,220,000;
        # line 19 = 500,000 + 80,000 (section 2013(f)(2)); line 20 = 1,200,000 / 4,220,000 x 580,000 = 164,928.91.
        # Transferee: 24 = 5,000,000 - 1,200,000; 32 = 1,465,800; 35 = 2,000,000 - 1,465,800 = 534,200.
        r = run(x={**X, "line21": "2000000.00"},
                section_2013f_adjustments=[{"fmv_increase_line1": "200000", "fmv_increase_line9": "300000",
                                            "additional_tax": "80000", "imposed_date": "2026-06-30"}])
        self.assertEqual((r["columns"][0]["line2"], r["worksheet"]["35"], r["columns"][0]["line5"]),
                         (D("164928.91"), D("534200.00"), D("164928.91")))
        self.assertTrue(r["section_2013f_box"])
        with self.assertRaises(ValueError):
            run(x={**X, "line21": "2000000.00"},
                section_2013f_adjustments=[{"fmv_increase_line1": "3", "fmv_increase_line9": "2",
                                            "additional_tax": "0", "imposed_date": "2026-06-30"}])
