"""Hand-checked tests for Missouri 2025 Form MO-2210 (taxora/state_mo_2210.py), MO-2210_2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MO2210(unittest.TestCase):
    def setUp(self):
        from taxora.state_mo_2210 import compute_mo2210
        self.f = compute_mo2210

    def test_nothing_paid_regular_and_short_agree(self):
        r = self.f(line1="10000")
        # 6 = 9,000; 15 = 2,250 a column. Days: 260/199/107 in 2025 and 105 in 2026; column d 90 days in 2026.
        # a: 2250 x 260/365 x .08 = 128.22 + 2250 x 105/365 x .07 = 45.31 -> 173.53; b 98.14 + 45.31; c 52.77 + 45.31; d 38.84
        self.assertEqual([r["28c" + c] for c in "abcd"], [D("173.53"), D("143.45"), D("98.08"), D("38.84")])
        self.assertEqual(r["29"], 454)
        s = self.f(line1="10000", short_method={})
        self.assertEqual((s["10"], s["11"], s["13"]), (9000, 454, 454))  # 9000 x .05043 = 453.87

    def test_short_method_days_paid_early(self):
        r = self.f(line1="10000", line3="4000", short_method={"estimated_payments": "2000", "equal_payments": True, "days_paid_early": "30"})
        # 10 = 9000 - 6000 = 3000; 11 = 151.29 -> 151; 12 = 3000 x 30 x .0001918 = 17.26 -> 17; 13 = 134
        self.assertEqual((r["10"], r["11"], r["12"], r["13"]), (3000, 151, 17, 134))
        with self.assertRaisesRegex(ValueError, "equal payments"):
            self.f(line1="10000", short_method={"estimated_payments": "2000"})

    def test_exceptions_and_thresholds(self):
        self.assertEqual(self.f(line1="10000", line3="9600")["29"], 0)   # line 4 = 400 < 500
        self.assertEqual(self.f(line1="10000", line3="3000", prior_year_tax="2000")["29"], 0)  # 3 >= 6
        self.assertEqual(self.f(line1="10000", farmer=True, farmer_paid_by_march_1=True)["29"], 0)
        # Exception 4: no tax on the actual income through August 31, so a-c owe nothing; d still owes 2,250 for 90 days.
        r = self.f(line1="10000", exception4_tax=["0", "0", "0"])
        self.assertEqual([r["25" + c] for c in "abc"], ["Exception 4"] * 3)
        self.assertEqual((r["28cd"], r["29"]), (D("38.84"), 39))
        # Exception 1 is checked against the paid-to-date line 20: 1,000 withheld a quarter, 2024 tax 4,000 -> 1,000 needed.
        r = self.f(line1="10000", line3="4000", prior_year_tax="4000")
        self.assertEqual(r["29"], 0)  # line 3 is not less than line 6

    def test_late_payment_and_overpayment_order(self):
        # 6 = 9,000, 15 = 2,250. Estimates: 2,250 on time in a and c, 0 in b; 2,250 paid July 15, 2025.
        r = self.f(line1="10000", regular_method={"estimated_payments": ["2250", "0", "2250", "0"],
                                                  "later_payments": [["2025-07-15", "2250"]]})
        # b's 2,250 is open June 15 to July 15: 30 days x 8% = 14.79. c is paid on time. d open to April 15, 2026: 38.84.
        self.assertEqual((r["28cb"], r["28cc"], r["28cd"]), (D("14.79"), D(0), D("38.84")))
        self.assertEqual(r["16c"], 4500)   # the late payment counts in the first column due on or after it
        self.assertEqual(r["29"], 54)

    def test_farmer_and_january_31(self):
        r = self.f(line1="9000", farmer=True)
        self.assertEqual((r["2"], r["15a"], r["15d"]), (6000, 0, 6000))
        r = self.f(line1="9000", farmer=True, balance_paid_by_january_31=True)
        self.assertEqual(r["29"], 0)

    def test_on_the_mo1040(self):
        from taxora.state_mo_1040 import compute_mo1040
        base = dict(filing_status="single", federal_agi="250000", reviewed=True)
        plain = compute_mo1040(**base)
        r = compute_mo1040(**base, mo2210={"short_method": {}})
        self.assertEqual(r["mo2210"]["1"], plain["36"])
        self.assertEqual(r["55"], r["mo2210"]["penalty"])
        self.assertEqual(r["56"], r["54"] + r["55"])
        with self.assertRaisesRegex(ValueError, "both entered"):
            compute_mo1040(**base, penalty="5", mo2210={})
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            compute_mo1040(**base, mo2210={"credits_42_44": "5"})



@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MO2210Screen(unittest.TestCase):
    def test_named_boxes(self):
        from taxora.entry_states import compute
        base = {"filing_status": "single", "federal_agi": "250000", "reviewed": "1"}
        r = compute("MO MO-1040", {**base, "mo2210.short_method.days_paid_early": "0"})
        self.assertEqual(r["55"], r["mo2210"]["13"])
        r = compute("MO MO-1040", {**base, "mo2210.regular_method.later_payments.1.date": "2025-07-15",
                                   "mo2210.regular_method.later_payments.1.amount": "100"})
        self.assertEqual(r["mo2210"]["8"], 100)
        self.assertEqual(r["55"], r["mo2210"]["29"])


if __name__ == "__main__":
    unittest.main()
