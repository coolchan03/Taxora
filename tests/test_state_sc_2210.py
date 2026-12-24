"""Hand-checked tests for South Carolina 2025 Form SC2210 (taxora/state_sc_2210.py), SC2210_2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class SC2210(unittest.TestCase):
    def setUp(self):
        from taxora.state_sc_2210 import compute_sc2210
        self.f = compute_sc2210

    def test_nothing_paid_rate_periods(self):
        r = self.f(line1="10000")
        # 8 = 9,000, 9 = 2,250. Column A: 76 + 92 + 92 + 105 = 365 days at 7% = 157.50 (32.79 + 39.70 + 39.70 + 45.31).
        self.assertEqual((r["18A"], r["20A"], r["22A"], r["24A"]), (76, 92, 92, 105))
        self.assertEqual((r["19A"], r["21A"], r["23A"], r["25A"]), (D("32.79"), D("39.70"), D("39.70"), D("45.31")))
        self.assertEqual((r["18B"], r["20C"], r["24D"]), (15, 15, 90))
        # B 304 days 131.18; C 212 days 91.48; D 90 days 38.84; total 419.00
        self.assertEqual(r["26"], 419)

    def test_january_31_and_waiver(self):
        r = self.f(line1="10000", balance_paid_by_january_31=True)
        # Periods end January 15 (15 days in period 4); no penalty for column D: 118.66 + 92.34 + 52.64 = 263.64.
        self.assertEqual((r["24A"], r["24D"], r["26"]), (15, 0, 264))
        r = self.f(line1="10000", balance_paid_by_january_31=True, waiver="64")
        self.assertEqual(r["26"], 200)
        with self.assertRaisesRegex(ValueError, "waiver"):
            self.f(line1="10000", waiver="1000")

    def test_late_payment_carry_lines(self):
        r = self.f(line1="10000", estimated_payments=["2250", "0", "2250", "2250"], later_payments=[["2025-07-15", "2250"]])
        # B open June 15 to July 15: 15 days in period 1 and 15 in period 2, 6.47 each.
        self.assertEqual((r["16B"], r["13C"], r["12C"], r["14C"], r["16C"]), (2250, 2250, 4500, 2250, 0))
        self.assertEqual((r["19B"], r["21B"], r["26"]), (D("6.47"), D("6.47"), 13))

    def test_thresholds_and_prior_year(self):
        self.assertEqual(self.f(line1="99")["26"], 0)                         # line 3 under $100
        self.assertEqual(self.f(line1="10000", line5="9950")["26"], 0)        # line 6 under $100
        self.assertEqual(self.f(line1="10000", prior_year_tax="0")["exception"], "2024 tax of $0")
        r = self.f(line1="10000", prior_year_tax="4000", prior_year_agi="160000")
        self.assertEqual((r["7"], r["8"], r["9A"]), (4400, 4400, 1100))       # 110% above $150,000
        r = self.f(line1="10000", prior_year_tax="4000", prior_year_agi="80000", married_filing_separately=True)
        self.assertEqual(r["7"], 4400)                                        # $75,000 for married filing separately
        self.assertEqual(self.f(line1="10000", line5="9000")["26"], 0)        # 8 not more than 5

    def test_farmers(self):
        self.assertEqual(self.f(line1="9000", farmer=True, farmer_paid_by_march_1=True)["exception"], "F")
        r = self.f(line1="9000", farmer=True)
        # 2210-F: 66 2/3% of 9,000 = 6,000 due January 15: 90 days x 7% = 103.56
        self.assertEqual((r["9A"], r["9D"], r["25D"], r["26"]), (0, 6000, D("103.56"), 104))

    def test_box_d_and_box_c(self):
        r = self.f(line1="10000", line5="4000", withheld=["4000", "0", "0", "0"])
        # 8 = 9,000. 4,000 withheld April 15 covers A (2,250) and 1,750 of B; B short 500 from June 15 to April 15.
        self.assertEqual((r["16A"], r["16B"]), (0, 500))
        with self.assertRaisesRegex(ValueError, "add up"):
            self.f(line1="10000", line5="4000", withheld=["1000", "0", "0", "0"])
        r = self.f(line1="10000", annualized_installments=["0", "0", "0", "9000"])
        self.assertEqual(r["26"], 155)  # 9,000 x 90/365 x 7% = 155.34

    def test_on_the_sc1040(self):
        from taxora.state_sc_sc1040 import compute_sc1040
        base = dict(filing_status="single", federal_taxable_income="200000", sc_withholding="1000", reviewed=True)
        plain = compute_sc1040(**base)
        r = compute_sc1040(**base, sc2210={})
        self.assertEqual(r["sc2210"]["1"], plain["line15"])
        self.assertEqual(r["sc2210"]["5"], 1000)
        self.assertEqual(r["line33"], r["sc2210"]["26"])
        self.assertEqual(r["line34"], plain["line34"] + r["line33"])
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_sc1040(**base, underpayment_penalty="5", sc2210={})


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class SC2210OnSC1041(unittest.TestCase):
    def test_fiduciary_return(self):
        from taxora.state_sc_sc1041 import compute_sc1041
        base = dict(federal_taxable_income="200000", reviewed=True)
        plain = compute_sc1041(**base)
        r = compute_sc1041(**base, sc2210={})
        self.assertEqual(r["sc2210"]["1"], plain["13"])
        self.assertEqual((r["19"], r["20"]), (r["sc2210"]["26"], plain["20"] + r["sc2210"]["26"]))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_sc1041(**base, payments={"19": "5"}, sc2210={})
