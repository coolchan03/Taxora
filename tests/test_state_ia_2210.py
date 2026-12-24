"""Hand-checked tests for Iowa 2025 Form IA 2210 (taxora/state_ia_2210.py), revenue.iowa.gov media/4399."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IA2210(unittest.TestCase):
    def setUp(self):
        from taxora.state_ia_2210 import compute_ia2210
        self.f = compute_ia2210

    def test_regular_matches_short(self):
        r = self.f(line1="10000")
        # 8 = 9,000, 17 = 2,250. Days counted through and including both ends: 246 + 120, 185 + 120, 93 + 120, 90.
        self.assertEqual([(r[f"23a_{c}_1"], r[f"23b_{c}_1"]) for c in "1234"], [(246, 120), (185, 120), (93, 120), (0, 90)])
        # 2,250 x 366 x .00027397 = 225.61; 305 days 188.01; 213 days 131.30; 90 days 55.48 -> 600.40
        self.assertEqual([r["25_" + c] for c in "1234"], [D("225.61"), D("188.01"), D("131.30"), D("55.48")])
        self.assertEqual(r["26"], 600)
        self.assertEqual(self.f(line1="10000", short_method={})["16"], 600)   # 9,000 x .0667122 = 600.41

    def test_short_method_full_payment(self):
        r = self.f(line1="10000", short_method={"full_payment": "9000", "full_payment_date": "2026-03-31"})
        # 13 = 30 days; 15 = 9,000 x 30 x .00027397 = 73.97 -> 74; 16 = 600 - 74
        self.assertEqual((r["12"], r["13"], r["15"], r["16"]), (9000, 30, 74, 526))
        with self.assertRaisesRegex(ValueError, "same amount"):
            self.f(line1="10000", line29="1000", short_method={})

    def test_thresholds_and_prior_year(self):
        self.assertEqual(self.f(line1="10000", line2="9850")["26"], 0)   # 3 under $200
        self.assertEqual(self.f(line1="10000", line5="9850")["26"], 0)   # 6 under $200
        r = self.f(line1="10000", prior_year_tax="4000", prior_year_agi="150001")
        self.assertEqual((r["7"], r["8"], r["17_1"]), (4400, 4400, 1100))
        self.assertEqual(self.f(line1="10000", prior_year_tax="4000", prior_year_agi="150000")["7"], 4000)
        self.assertEqual(self.f(line1="10000", line5="9000")["26"], 0)   # 8 not more than 5
        self.assertEqual(self.f(line1="10000", farmer=True, farmer_exempt=True)["26"], 0)
        # Not exempt: IA 2210F. 66.7% of 10,000 = 6,670, nothing paid, 105 days to April 30: 6,670 x 105 x .00027397 = 191.87
        r = self.f(line1="10000", farmer=True)
        self.assertEqual((r["form"], r["6"], r["9"], r["26"]), ("IA 2210F", 6670, 105, 192))

    def test_late_payment_and_fewer_installments(self):
        r = self.f(line1="10000", line29="9000", regular_method={"estimated_payments": ["2250", "0", "2250", "2250"],
                                                                 "later_payments": [["2025-07-30", "2250"]]})
        # 2,250 for June 30 paid July 30: 31 days including both ends x .00027397 = 19.11
        self.assertEqual((r["23a_2_1"], r["24a_2_1"], r["26"]), (31, D("19.11"), 19))
        r = self.f(line1="10000", installments=2)
        self.assertEqual((r["17_1"], r["17_3"], r["17_4"]), (0, 4500, 4500))
        with self.assertRaisesRegex(ValueError, "line 29"):
            self.f(line1="10000", line29="5", regular_method={})

    def test_on_the_ia1040(self):
        from taxora.state_ia_1040 import compute_ia1040
        base = dict(filing_status="single", federal_agi="200000", federal_taxable_income="185000", reviewed=True)
        plain = compute_ia1040(**base)
        r = compute_ia1040(**base, ia2210={"short_method": {}})
        self.assertEqual(r["ia2210"]["1"], plain["18"])
        self.assertEqual((r["35"], r["37"]), (r["ia2210"]["16"], plain["37"] + r["ia2210"]["16"]))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_ia1040(**base, estimate_penalty="5", ia2210={})

    def test_screen(self):
        from taxora.entry_states import compute
        r = compute("IA IA 1040", {"filing_status": "single", "federal_agi": "200000", "federal_taxable_income": "185000",
                                   "reviewed": "1", "ia2210.regular_method.withheld.a": "0"})
        self.assertEqual(r["35"], r["ia2210"]["26"])



@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IA2210F(unittest.TestCase):
    def test_farmers_and_fishers(self):
        from taxora.state_ia_2210 import compute_ia2210f
        r = compute_ia2210f(line1="10000", line7="2000", prior_year_tax="5000", payment_date="2026-02-14")
        # 6 = the smaller of 6,670 and 5,000; 8 = 3,000; 30 days: 3,000 x 30 x .00027397 = 24.66
        self.assertEqual((r["6"], r["8"], r["9"], r["10"]), (5000, 3000, 30, 25))
        self.assertEqual(compute_ia2210f(line1="10000", paid_by_march_1=True)["10"], 0)
        self.assertEqual(compute_ia2210f(line1="10000", line7="7000")["10"], 0)
        with self.assertRaisesRegex(ValueError, "before January 15"):
            compute_ia2210f(line1="10000", payment_date="2025-12-31")


if __name__ == "__main__":
    unittest.main()
