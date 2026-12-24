"""Hand-checked tests for West Virginia 2025 Form IT-210 (taxora/state_wv_it210.py), 2025 IT-140 booklet pages 47-52."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT210(unittest.TestCase):
    def setUp(self):
        from taxora.state_wv_it210 import compute_it210
        self.f = compute_it210

    def test_regular_and_short_methods(self):
        r = self.f(line1="10000", prior_year_tax="9500")
        # 8 = 9,000; 1 = 2,250. Q1: 260 days x .000336 + 105 x .000315 = .120435 -> 270.98; Q4: 90 x .000315 -> 63.79.
        self.assertEqual([r["12" + c] for c in "abcd"], [D("270.98"), D("224.86"), D("155.31"), D("63.79")])
        self.assertEqual(r["13"], D("714.94"))
        s = self.f(line1="10000", prior_year_tax="9500", short_method={})
        self.assertEqual(s["III6"], D("715.09"))   # 9,000 x .079454: within 0.2 dollars of the regular method
        s = self.f(line1="10000", prior_year_tax="9500", short_method={"days_paid_early": "10"})
        self.assertEqual((s["III7"], s["13"]), (D("30.24"), D("684.85")))   # 9,000 x 10 x .000336

    def test_february_1_and_late_payment(self):
        r = self.f(line1="10000", prior_year_tax="9500", return_paid_on="2026-01-30")
        # No fourth-quarter penalty; Q1 ends January 30: 260 x .000336 + 30 x .000315 = .09681 -> 217.82
        self.assertEqual((r["12a"], r["12d"], r["13"]), (D("217.82"), D(0), D("491.68")))
        r = self.f(line1="10000", prior_year_tax="9500", estimated_payments_total="9000",
                   regular_method={"estimated_payments": ["2250", "0", "2250", "2250"], "later_payments": [["2025-07-15", "2250"]]})
        # June 15's 2,250 paid July 15: 30 days x .000336 = 22.68
        self.assertEqual((r["12b"], r["13"]), (D("22.68"), D("22.68")))
        self.assertEqual((r["2c"], r["6c"], r["8c"]), (4500, 2250, 0))

    def test_exceptions_and_farmers(self):
        self.assertEqual(self.f(line1="10000", line4="9500", prior_year_tax="9500")["13"], 0)   # 5 under $600
        self.assertEqual(self.f(line1="4000", prior_year_tax="0")["exception"], "no prior-year tax")
        self.assertEqual(self.f(line1="6000", prior_year_tax="0")["8"], 5400)   # 7 zero and 3 over $5,000: line 6
        self.assertEqual(self.f(line1="9000", farmer=True, prior_year_tax="9000", return_paid_on="2026-03-01")["13"], 0)
        r = self.f(line1="9000", farmer=True, prior_year_tax="9000")
        self.assertEqual((r["1a"], r["1d"], r["12d"]), (0, D("6000.00"), D("170.10")))   # 6,000 x 90 x .000315
        with self.assertRaisesRegex(ValueError, "line 7"):
            self.f(line1="10000")

    def test_on_the_it140(self):
        from taxora.state_wv_it140 import compute_it140
        base = dict(filing_status=1, federal_agi="150000", total_exemptions=1, reviewed=True)
        plain = compute_it140(**base)
        r = compute_it140(**base, it210={"prior_year_tax": "9000"})
        self.assertEqual(r["it210"]["1"], plain["line8"])
        self.assertEqual((r["line12"], r["line14"]), (r["it210"]["13"], plain["line14"] + r["it210"]["13"]))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_it140(**base, penalty_it210="5", it210={"prior_year_tax": "9000"})
        from taxora.entry_states import compute
        s = compute("WV IT-140", {"filing_status": "1", "federal_agi": "150000", "total_exemptions": "1", "reviewed": "1",
                                  "it210.prior_year_tax": "9000"})
        self.assertEqual(s["line12"], s["it210"]["13"])


if __name__ == "__main__":
    unittest.main()
