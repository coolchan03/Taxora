"""Hand-checked tests for Oklahoma 2025 Form OW-8-P (taxora/state_ok_ow8p.py), OW-8-P-2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OW8P(unittest.TestCase):
    def setUp(self):
        from taxora.state_ok_ow8p import compute_ow8p
        self.f = compute_ow8p

    def test_nothing_paid(self):
        r = self.f(line1="10000", prior_year_tax="9000")
        # 8 = 70% of 10,000 = 7,000; 9 = 1,750. 20% a year: 365, 304, 212 and 90 days.
        self.assertEqual([r["18" + c] for c in "ABCD"], [D("350.00"), D("291.51"), D("203.29"), D("86.30")])
        self.assertEqual(r["19"], 931)

    def test_earliest_first_and_prepayments(self):
        r = self.f(line1="10000", prior_year_tax="9000", payments_total="2000",
                   payments=[["2025-04-10", "1000"], ["2025-05-15", "1000"]])
        # Q1: 750 past due April 15 to May 15 (30 days) = 12.33; the 250 left over cuts Q2 to 1,500 for 304 days = 249.86.
        self.assertEqual((r["10bA"], r["10bB"]), (1000, 1000))
        self.assertEqual((r["18A"], r["18B"]), (D("12.33"), D("249.86")))
        r = self.f(line1="10000", prior_year_tax="9000", payments_total="7000",
                   payments=[["2025-06-15", "3500"], ["2026-01-15", "3500"]])
        # Q1 open 61 days (58.49); Q3 open September 15 to January 15, 122 days (116.99).
        self.assertEqual([r["18" + c] for c in "ABCD"], [D("58.49"), D(0), D("116.99"), D(0)])
        r = self.f(line1="10000", prior_year_tax="9000", payments_total="7000", payments=[["2026-02-14", "7000"]])
        self.assertEqual(r["10bD"], 0)   # after January 15: a prepayment used only in Part 3

    def test_thresholds(self):
        self.assertEqual(self.f(line1="999", prior_year_tax="0")["19"], 0)
        self.assertEqual(self.f(line1="10000", line5="9600", prior_year_tax="0")["19"], 0)
        self.assertEqual(self.f(line1="10000", prior_year_return_required=False)["exception"], "no 2024 return required")
        self.assertEqual(self.f(line1="10000", line5="2000", prior_year_tax="2000")["19"], 0)  # 5 >= 8
        with self.assertRaisesRegex(ValueError, "2024 tax liability"):
            self.f(line1="10000")
        with self.assertRaisesRegex(ValueError, "add up"):
            self.f(line1="10000", prior_year_tax="9000", payments_total="500")

    def test_return_filed_early_and_annualized(self):
        r = self.f(line1="10000", prior_year_tax="9000", return_filed_on="2026-02-14")
        self.assertEqual(r["18D"], D("28.77"))   # 1,750 x 30 days x 20% / 365
        r = self.f(line1="10000", prior_year_tax="9000", annualized_installments=["0", "0", "0", "7000"])
        self.assertEqual(r["19"], 345)            # 7,000 x 90 x 20% / 365 = 345.21

    def test_on_form_511(self):
        from taxora.state_ok_511 import compute_511
        base = dict(filing_status="single", line_1_federal_agi="150000", reviewed=True)
        r = compute_511(**base, ow8p={"prior_year_tax": "5000"})
        # 8 = 70% of 6,588 = 4,612; 1,153 a quarter for 971 days in all at 20% = 613.47
        self.assertEqual((r["ow8p"]["1"], r["ow8p"]["8"], r["40"]), (r["14"], 4612, 613))
        self.assertEqual(r["42"], r["39"] + 613)
        with self.assertRaisesRegex(ValueError, "not both"):
            compute_511(**base, line_40_estimated_tax_interest="5", ow8p={})

    def test_overpayment_less_interest(self):
        from taxora.state_ok_511 import compute_511
        r = compute_511(filing_status="single", line_1_federal_agi="150000", line_21_withholding="7000",
                        line_40_estimated_tax_interest="100", reviewed=True)
        # Line 40 comes off the line 34 overpayment before lines 35-38.
        self.assertEqual((r["38"], r["42"]), (r["34"] - 100, 0))
        r = compute_511(filing_status="single", line_1_federal_agi="150000", line_21_withholding="6600",
                        line_40_estimated_tax_interest="100", reviewed=True)
        self.assertEqual((r["34"], r["38"], r["42"]), (12, 0, 88))


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class OW8POn511NR(unittest.TestCase):
    def test_nonresident_return(self):
        from taxora.state_ok_511 import compute_511nr
        r = compute_511nr(filing_status="single", line_1_oklahoma_source_income="150000", line_2_federal_agi="150000",
                          reviewed=True, ow8p={"prior_year_tax": "5000"})
        self.assertEqual((r["ow8p"]["1"], r["40"]), (r["18"], r["ow8p"]["19"]))
        self.assertEqual(r["42"], r["39"] + r["40"])
