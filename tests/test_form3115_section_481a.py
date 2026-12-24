import unittest
from decimal import Decimal as D

from taxora.form3115_section_481a import section_481a


def run(**kw):
    base = dict(components=["40000", "-8000"], year_of_change=2025, reviewed=True)
    base.update(kw)
    return section_481a(**base)


class Form3115Tests(unittest.TestCase):
    def test_instructions_example_spread_over_four_years(self):
        r = run()
        self.assertEqual(r["line26_net_adjustment"], D("32000.00"))
        self.assertEqual(r["period_years"], 4)
        self.assertEqual(r["schedule"], {2025: D("8000.00"), 2026: D("8000.00"), 2027: D("8000.00"), 2028: D("8000.00")})

    def test_negative_adjustment_one_year(self):
        r = run(components=["-5000"])
        self.assertEqual(r["period_years"], 1)
        self.assertEqual(r["schedule"], {2025: D("-5000.00")})

    def test_exam_two_years_and_odd_cents(self):
        r = run(components=["1001.01"], under_examination=True)
        self.assertEqual(r["schedule"], {2025: D("500.50"), 2026: D("500.51")})

    def test_zero_adjustment_no_schedule(self):
        r = run(components=["100", "-100"])
        self.assertEqual(r["schedule"], {})
        self.assertEqual(r["direction"], "none")

    def test_four_year_odd_cents_land_in_last_year(self):
        r = run(components=["100.03"])
        self.assertEqual(sum(r["schedule"].values()), D("100.03"))
        self.assertEqual(r["schedule"][2028], D("25.03"))

    def test_refusals(self):
        for kw in (dict(components=[]), dict(functional_currency_change=True),
                   dict(under_examination=True, exam_special_category=True), dict(year_of_change=2017), dict(reviewed=False)):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
