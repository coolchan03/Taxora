"""2024 Schedule B and Schedule C, checked by hand against f1040sb--2024.pdf and f1040sc--2024.pdf."""
import unittest

from taxora.schedule_b import ScheduleBError, schedule_b
from taxora.schedule_c import ScheduleCError, schedule_c


def business(**kw):
    base = dict(gross_receipts="50000.00", returns="1000.00", other_income="200.00", cogs="10000.00",
                expenses={"8": "500.00", "18": "300.00"}, line27b="400.00",
                other_expenses=[("Software", "120.00"), ("Bank fees", "30.00")], home_office="0.00",
                tax_year=2024)
    base.update(kw)
    return schedule_c(**base)


class ScheduleC2024(unittest.TestCase):
    def test_lines_27a_and_27b_follow_the_2024_form(self):
        r = business()
        # 3 = 50000-1000; 5 = 49000-10000; 7 = 39000+200; 27a = 120+30; 28 = 800+400+150.
        self.assertEqual((r["line3"], r["line5"], r["line7"]), ("49000.00", "39000.00", "39200.00"))
        self.assertEqual((r["line27a"], r["line27b"]), ("150.00", "400.00"))
        self.assertEqual((r["line28"], r["line29"], r["line31"]), ("1350.00", "37850.00", "37850.00"))
        self.assertEqual(r["tax_year"], 2024)

    def test_2025_keyword_is_refused_for_2024_and_the_reverse(self):
        with self.assertRaisesRegex(ScheduleCError, "Line 27a is figured"):
            business(line27a="0.00")
        with self.assertRaisesRegex(ScheduleCError, "Line 27b .* required"):
            business(line27b=None)
        with self.assertRaisesRegex(ScheduleCError, "Line 27b is figured"):
            business(tax_year=2025, line27a="0.00")

    def test_other_years_and_2025_amortization_are_refused(self):
        with self.assertRaisesRegex(ScheduleCError, "not built"):
            business(tax_year=2023)
        with self.assertRaisesRegex(ScheduleCError, "not verified"):
            business(form4562_amortization={})


class ScheduleB2024(unittest.TestCase):
    def test_totals_and_part_iii_gate(self):
        r = schedule_b(interest=[("Bank", "1600.00")], excludable="50.00", dividends=[("Fund", "20.00")],
                       part3={"7a": False, "8": False}, year=2024)
        self.assertEqual((r["line2"], r["line4"], r["line6"], r["tax_year"]),
                         ("1600.00", "1550.00", "20.00", 2024))
        self.assertTrue(r["part3_required"])
        with self.assertRaisesRegex(ScheduleBError, "Part III"):
            schedule_b(interest=[], excludable="0", dividends=[("Fund", "1500.01")], year=2024)
        self.assertFalse(schedule_b(interest=[("Bank", "1500.00")], excludable="0", dividends=[],
                                    year=2024)["part3_required"])

    def test_other_years_are_refused(self):
        with self.assertRaisesRegex(ScheduleBError, "not built"):
            schedule_b(interest=[], excludable="0", dividends=[], year=2023)


if __name__ == "__main__":
    unittest.main()
