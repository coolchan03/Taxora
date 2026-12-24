"""Hand-checked tests for North Dakota 2025 Schedule ND-1UT (taxora/state_nd_nd1ut.py), SFN 28704 (12-2025)."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ND1UT(unittest.TestCase):
    def setUp(self):
        from taxora.state_nd_nd1ut import compute_nd1ut
        self.f = compute_nd1ut

    def test_nothing_paid_rounded_factors(self):
        r = self.f(line1="10000", prior_year_tax="9500")
        # 6 = 9,000; 7 = 2,250. 365/365 = 1.000 -> .120; 304 -> .833 -> .100; 212 -> .581 -> .070; 90 -> .247 -> .030
        self.assertEqual([r[f"16d{c}_1"] for c in "abcd"], [D("0.120"), D("0.100"), D("0.070"), D("0.030")])
        self.assertEqual([r["16e" + c] for c in "abcd"], [D("270.00"), D("225.00"), D("157.50"), D("67.50")])
        self.assertEqual(r["17"], 720)

    def test_own_quarter_first_then_earliest(self):
        r = self.f(line1="10000", prior_year_tax="9500", estimated_payments_total="9000",
                   estimated_payments=["0", "4500", "2250", "2250"])
        # June's 4,500 pays June first, then the April 2,250 as of June 15: 61 days -> .167 -> .020 -> 45.00
        self.assertEqual([r["15" + c] for c in "abcd"], [2250, 0, 0, 0])
        self.assertEqual((r["13b"], r["16aa_1"].isoformat(), r["16ea"], r["17"]), (0, "2025-06-15", D("45.00"), 45))
        r = self.f(line1="10000", prior_year_tax="9500", estimated_payments_total="9000",
                   estimated_payments=["0", "2250", "2250", "2250"], later_payments=[["2025-05-15", "2250"]])
        self.assertEqual((r["16ba_1"], r["16ea"]), (30, D("22.50")))   # 30 days -> .082 -> .010

    def test_thresholds_and_exceptions(self):
        self.assertEqual(self.f(line1="10000", line3="9100", prior_year_tax="9500")["17"], 0)    # 4 under $1,000
        self.assertEqual(self.f(line1="10000", prior_year_tax="900")["17"], 0)                  # 5 under $1,000
        self.assertEqual(self.f(line1="10000", federal_estimates_required=False)["17"], 0)
        self.assertEqual(self.f(line1="10000", prior_year_tax="5000", moved_in_2024=True)["6"], 9000)
        r = self.f(line1="9000", prior_year_tax="9000", exception="A")
        self.assertEqual((r["6"], r["7a"], r["7d"], r["17"]), (6000, 0, 6000, 180))   # 6,000 x .030
        r = self.f(line1="10000", prior_year_tax="9500", exception="C")
        self.assertEqual((r["7d"], r["17"]), (0, 653))                                # 270 + 225 + 157.50
        r = self.f(line1="10000", prior_year_tax="9500", exception="D", nd_income_began="3")
        self.assertEqual((r["7b"], r["7c"], r["7d"]), (0, 4500, 4500))
        with self.assertRaisesRegex(ValueError, "line 5"):
            self.f(line1="10000")

    def test_on_the_nd1(self):
        from taxora.state_nd_nd1 import compute_nd1
        base = dict(filing_status="single", federal_agi="400000", federal_taxable_income="380000", reviewed=True)
        plain = compute_nd1(**base)
        r = compute_nd1(**base, nd1ut={"prior_year_tax": "5000"})
        self.assertEqual(r["nd1ut"]["1"], plain["25"])
        self.assertEqual((r["37"], r["36"]), (r["nd1ut"]["17"], plain["36"] + r["nd1ut"]["17"]))
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_nd1(**base, estimate_interest="5", nd1ut={"prior_year_tax": "5000"})
        from taxora.entry_states import compute
        s = compute("ND ND-1", {"filing_status": "single", "federal_agi": "400000", "federal_taxable_income": "380000",
                                     "reviewed": "1", "nd1ut.prior_year_tax": "5000"})
        self.assertEqual(s["37"], s["nd1ut"]["17"])


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ND1RefundLessInterest(unittest.TestCase):
    def test_interest_reduces_the_refund(self):
        from taxora.state_nd_nd1 import compute_nd1
        base = dict(filing_status="single", federal_agi="400000", federal_taxable_income="380000", reviewed=True)
        tax = compute_nd1(**base)["25"]
        r = compute_nd1(**base, withholding=str(tax + 100), estimate_interest="30")
        self.assertEqual((r["29"], r["32"], r["36"]), (100, 70, 0))
        r = compute_nd1(**base, withholding=str(tax + 100), estimate_interest="130")
        self.assertEqual((r["32"], r["36"]), (0, 30))
        with self.assertRaisesRegex(ValueError, "34 and 35"):
            compute_nd1(**base, withholding=str(tax + 100), penalty_interest="5")
