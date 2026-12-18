import unittest
from decimal import Decimal as D

from taxora.state_ga_form500 import form500
from taxora.state_ga_schedule1 import compute_schedule1, military_exclusion, retirement_exclusion


class GaSchedule1Tests(unittest.TestCase):
    def test_retirement_exclusion_age_65(self):
        # earned 8,000 -> 5,000 cap; unearned 30,000 + 20,000 = 50,000; total 55,000 under the $65,000 maximum
        l15, l16, l17 = retirement_exclusion(age=66, earned_income="8000", unearned_items=("30000", "20000"))
        self.assertEqual((l15, l16, l17), (D("55000.00"), D("65000"), D("55000.00")))

    def test_retirement_exclusion_capped(self):
        _, _, l17 = retirement_exclusion(age=63, earned_income="0", unearned_items=("90000",))
        self.assertEqual(l17, D("35000"))
        _, _, l17 = retirement_exclusion(age=70, earned_income="0", unearned_items=("90000",))
        self.assertEqual(l17, D("65000"))
        _, m, _ = retirement_exclusion(age=50, permanently_disabled=True, unearned_items=("1000",))
        self.assertEqual(m, D("35000"))

    def test_negative_unearned_floors_at_zero(self):
        self.assertEqual(retirement_exclusion(age=65, earned_income="-500", unearned_items=("-2000", "500"))[0], D("0.00"))

    def test_military_exclusion(self):
        self.assertEqual(military_exclusion(age=55, taxable_military_retirement="10000"), D("10000.00"))
        self.assertEqual(military_exclusion(age=55, taxable_military_retirement="30000", georgia_earned_income="10000"), D("17500.00"))
        self.assertEqual(military_exclusion(age=55, taxable_military_retirement="30000", georgia_earned_income="20000"), D("30000.00"))
        self.assertEqual(military_exclusion(age=55, taxable_military_retirement="50000", georgia_earned_income="20000"), D("35000.00"))

    def test_schedule_totals_and_form500_line9(self):
        r = compute_schedule1(additions=("1000", "0", "500", "0", "250"), retirement_taxpayer="35000", social_security="12000",
                              us_obligations="400", reviewed=True)
        self.assertEqual((r["line6"], r["line13"], r["line14"]), (D("1750.00"), D("47400.00"), D("-45650.00")))
        out = form500(status="single", federal_agi="90000", schedule1_net_adjustment=str(r["line14"]), reviewed=True)
        self.assertEqual(out["line10"], D("44350.00"))        # 90,000 - 45,650
        self.assertEqual(out["line13"], D("32350.00"))        # less the $12,000 standard deduction
        self.assertEqual(out["line16"], D("1679"))            # 32,350 x 5.19% = 1,678.97

    def test_refusals(self):
        with self.assertRaises(ValueError):
            retirement_exclusion(age=55, unearned_items=("1000",))
        with self.assertRaises(ValueError):
            military_exclusion(age=62, taxable_military_retirement="100")
        for kw in (dict(part_year_or_nonresident=True), dict(additions=("0",) * 4), dict(social_security="-1"), dict(reviewed=False)):
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_schedule1(**{"reviewed": True, **kw})


if __name__ == "__main__":
    unittest.main()
