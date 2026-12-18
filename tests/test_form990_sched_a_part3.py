"""Schedule A (Form 990) Part III (taxora/form990_sched_a_part3.py). Synthetic values, hand-checked.
Source: f990sa--2025.pdf Part III; i990sa--2025.pdf lines 7a, 7b, 11, 15, 17."""
import unittest
from decimal import Decimal as D

from taxora.form990_sched_a_part3 import YEARS, part3

KEYS = ("1", "2", "3", "4", "5", "7a", "10a", "10b", "11", "12")


def yr(**kw):
    out = {y: "0" for y in YEARS}
    out.update({int(k[1:]): v for k, v in kw.items()})
    return out


def run(rows=None, **kw):
    base = {k: yr() for k in KEYS}
    base.update(rows or {})
    a = dict(rows=base, payors_7b=[], first_five_years=False, line16_prior_public="0",
             line18_prior_investment="0", reviewed=True)
    a.update(kw)
    return part3(**a)


class Part3Tests(unittest.TestCase):
    def test_hand_case(self):
        # 2025 only: gifts 200,000; related receipts 700,000; interest 100,000 -> 13 = 1,000,000.
        # 7a = 50,000 (disqualified). 7b: payor 120,000 vs max(5,000, 1% x 1,000,000 = 10,000)
        # -> excess 110,000. 7c = 160,000; 8 = 900,000 - 160,000 = 740,000 -> 15 = 74.00%.
        # 17 = 100,000 / 1,000,000 = 10%. 15 > 33 1/3% and 17 <= 33 1/3%: line 19a.
        r = run({"1": yr(y2025="200000.00"), "2": yr(y2025="700000.00"),
                 "7a": yr(y2025="50000.00"), "10a": yr(y2025="100000.00")},
                payors_7b=[{"name": "P", "years": yr(y2025="120000.00")}])
        self.assertEqual((r["13"][2025], r["7b"][2025], r["7c"][2025], r["8"]["f"]),
                         (D("1000000.00"), D("110000.00"), D("160000.00"), D("740000.00")))
        self.assertEqual((r["15"], r["17"]), (D("74.00"), D("10")))
        self.assertIn("19a", r["status"])

    def test_floor_is_5000_for_small_organizations(self):
        # line 13 = 100,000 -> 1% = 1,000 < 5,000: payor of 8,000 gives excess 3,000.
        r = run({"1": yr(y2025="100000.00")},
                payors_7b=[{"name": "P", "years": yr(y2025="8000.00")}])
        self.assertEqual(r["7b"][2025], D("3000.00"))

    def test_investment_income_over_a_third_fails(self):
        # 10c / 13 = 400 / 1,000 = 40% > 33 1/3%.
        r = run({"1": yr(y2025="600.00"), "10a": yr(y2025="400.00")})
        self.assertEqual(r["17"], D("40"))
        self.assertIn("line 20", r["status"])

    def test_prior_year_test(self):
        r = run({"1": yr(y2025="1000.00")}, line16_prior_public="50.00",
                line18_prior_investment="20")
        # 2025: 15 = 100%, 17 = 0 -> 19a already; so use a failing 2025.
        self.assertIn("19a", r["status"])
        r = run({"1": yr(y2025="100.00"), "7a": yr(y2025="90.00")}, line16_prior_public="50.00",
                line18_prior_investment="20")
        self.assertIn("19b", r["status"])

    def test_first_five_years_stops(self):
        r = run({"1": yr(y2025="100.00")}, first_five_years=True)
        self.assertNotIn("15", r)

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 13"):
            run()
        with self.assertRaisesRegex(ValueError, "line 8"):
            run({"1": yr(y2025="100.00"), "7a": yr(y2025="100.01")})
        with self.assertRaises(ValueError):
            run({"1": {2021: "1"}})
        with self.assertRaises(ValueError):
            run({"1": yr(y2025="1.00")}, reviewed=False)


if __name__ == "__main__":
    unittest.main()
