"""Hand-checked tests for District of Columbia 2025 Form D-2210 (taxora/state_dc_d2210.py), 2025 D-40 booklet."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class D2210(unittest.TestCase):
    def setUp(self):
        from taxora.state_dc_d2210 import compute_d2210
        self.f = compute_d2210

    def test_nothing_paid(self):
        r = self.f(line1="10000")
        # 5 = 9,000; 7 = 2,250 / 4,500 / 6,750 / 9,000; 11 = 39.38 + 119.25 + 236.93 + 233.10 = 628.66
        self.assertEqual([r["9" + c] for c in "abcd"], [2250, 4500, 6750, 9000])
        self.assertEqual([r["11" + c] for c in "abcd"], [D("39.38"), D("119.25"), D("236.93"), D("233.10")])
        self.assertEqual(r["12"], 629)

    def test_prior_year_and_payments(self):
        # 2024 tax 4,000 -> 110% = 4,400 = line 5; 6 = 1,100. Withholding 2,000 counts 500 a period.
        r = self.f(line1="10000", withholding="2000", estimated_payments_total="1000", prior_year_tax="4000",
                   estimated_payments=["0", "0", "1000", "0"])
        self.assertEqual((r["4"], r["5"], r["6"]), (4400, 4400, 1100))
        self.assertEqual([r["8" + c] for c in "abcd"], [500, 1000, 2500, 3000])
        # 9 = 600, 1,200, 800, 1,400: 10.50 + 31.80 + 28.08 + 36.26 = 106.64
        self.assertEqual([r["9" + c] for c in "abcd"], [600, 1200, 800, 1400])
        self.assertEqual(r["12"], 107)
        # Not a resident all of 2024: line 5 is 90% of 2025 alone.
        self.assertEqual(self.f(line1="10000", prior_year_tax="4000", resident_all_of_2024=False)["5"], 9000)

    def test_exceptions(self):
        self.assertEqual(self.f(line1="10000", prior_year_tax="0")["exception"], "no 2024 DC tax")
        self.assertEqual(self.f(line1="10000", withholding="9950")["exception"], "less than $100 due")
        self.assertEqual(self.f(line1="100000", withholding="91000")["exception"], "less than 10% due")
        self.assertEqual(self.f(line1="10000", withholding="4400", prior_year_tax="4000")["exception"], "paid the required amount")
        with self.assertRaisesRegex(ValueError, "each period"):
            self.f(line1="10000", estimated_payments_total="500")

    def test_annualized(self):
        r = self.f(line1="10000", annualized_amounts=["0", "0", "0", "9000"])
        self.assertEqual((r["9d"], r["12"]), (9000, 233))
        with self.assertRaisesRegex(ValueError, "running totals"):
            self.f(line1="10000", annualized_amounts=["5000", "0", "0", "9000"])

    def test_on_the_d40(self):
        from taxora.state_dc_d40 import compute_d40
        base = dict(filing_status="single", federal_agi="150000", reviewed=True)
        plain = compute_d40(**base)
        r = compute_d40(**base, d2210={})
        self.assertEqual(r["d2210"]["1"], plain["24"] - plain["30"])
        self.assertEqual((r["40"], r["42"]), (r["d2210"]["12"], plain["42"] + r["d2210"]["12"]))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_d40(**base, underpayment_interest="5", d2210={})
        from taxora.entry_states import compute
        s = compute("DC D-40", {"filing_status": "single", "federal_agi": "150000", "reviewed": "1", "d2210.resident_all_of_2024": "1"})
        self.assertEqual(s["40"], s["d2210"]["12"])


if __name__ == "__main__":
    unittest.main()
