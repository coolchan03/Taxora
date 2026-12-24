"""Hand-checked tests for Arizona 2025 Form 221 (taxora/state_az_221.py) and its link to Form 140 line 76.

Sources: the 2025 Form 221 and instructions and the Department's interest rate table, pinned in
data/az-2025-sources-sha256.json. 7% a year in each rate period (7% for January-March 2026 from the table), days / 365.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_az_140 import compute_az140
from taxora.state_az_221 import compute_az221


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form221(unittest.TestCase):
    def test_nothing_paid(self):
        # 9 = 90% of 10,000; 11 = 2,250 each, all unpaid to April 15, 2026.
        r = compute_az221(line2="10000")
        # Column (a): 76, 92, 92 and 105 days. 2,250 x 76/365 x 7% = 32.79; x 92/365 = 39.70 (twice); period 4 on
        # 2,250 + 112.19 of penalty still unpaid on January 1: 2,362.19 x 105/365 x 7% = 47.57. Total 159.76.
        self.assertEqual([r[f"{k}a_1"] for k in ("17", "20", "23", "26")], [76, 92, 92, 105])
        self.assertEqual([r[k + "a"] for k in ("18", "21", "24", "27", "28")],
                         [D("32.79"), D("39.70"), D("39.70"), D("47.57"), D("159.76")])
        # (b) from June 16: 14 days in period 1; (c) 15, 92, 105; (d) 90.
        self.assertEqual((r["17b_1"], r["20c_1"], r["26d_1"]), (14, 15, 90))
        self.assertEqual([r["29" + c] for c in "abcd"], [D("159.76"), D("132.47"), D("92.41"), D("38.84")])
        self.assertEqual(r["30c"], 423)

    def test_payments_apply_to_the_earliest_underpayment_and_compound(self):
        # Nothing paid in (a); each later column pays 2,250 on its due date and 2,250 more comes on February 14, 2026.
        r = compute_az221(line2="10000", estimated_payments=["0", "2250", "2250", "2250"],
                          later_payments=[["2026-02-14", "2250"]])
        # (a) is paid June 16: 62 days, 2,250 x 62/365 x 7% = 26.75.
        self.assertEqual((r["17a_1"], r["28a"]), (62, D("26.75")))
        # (b) from June 16 to September 15: 14 days (6.04) and 77 days (33.23).
        self.assertEqual((r["18b"], r["21b"]), (D("6.04"), D("33.23")))
        # (c) from September 15 to January 15: 15 days (6.47), 92 days (39.70), and 15 days in 2026 on
        # 2,250 + 46.17 = 2,296.17: 6.61. (d) from January 15 to February 14: 30 days, 12.95.
        self.assertEqual((r["21c"], r["24c"], r["27c"], r["26d_1"], r["27d"]),
                         (D("6.47"), D("39.70"), D("6.61"), 30, D("12.95")))
        self.assertEqual(r["30c"], 132)  # 131.75

    def test_ten_percent_limit_and_waiver(self):
        # At 30% in period 4, column (a) reaches 316.05, above 10% of 2,250 = 225.00.
        r = compute_az221(line2="10000", rate_period_4="0.30")
        self.assertEqual((r["27a"], r["28a"], r["29a"]), (D("203.86"), D("316.05"), D("225.00")))
        r = compute_az221(line2="10000", waiver="100")
        self.assertEqual((r["30a"], r["30c"]), (423, 323))
        with self.assertRaises(ValueError):
            compute_az221(line2="10000", waiver="1000")

    def test_exceptions(self):
        self.assertIn("exception", compute_az221(line2="10000", federal_relief=True))
        self.assertIn("exception", compute_az221(line2="10000", line5="9500"))  # 6 = 500
        self.assertIn("exception", compute_az221(line2="10000", farmer_filed_by_march_1=True))
        r = compute_az221(line2="10000", filed_and_paid_by_january_31=True)
        self.assertEqual((r["29d"], r["30c"]), (0, 385))  # 423.48 - 38.84 = 384.64

    def test_annualized_worksheet(self):
        # 4 = 2,135; 9 = 1,922 (1,921.5); 19 = 481. Line 1: 10,000, 20,000, 40,000, 100,000; standard deduction 14,600.
        # A: 40,000 - 14,600 = 25,400; 2.5% = 635; x 22.5% = 143. B: 48,000 -> 33,400 -> 835 x 45% = 376; 18 = 233.
        # C: 60,000 -> 45,400 -> 1,135 x 67.5% = 766; 18 = 390. D: 100,000 -> 85,400 -> 2,135 x 90% = 1,922; 18 = 1,156.
        r = compute_az221(line2="2135", annualized={"line1": ["10000", "20000", "40000", "100000"], "line7": "14600"})
        w = r["worksheet"]
        self.assertEqual([w["18" + c] for c in "abcd"], [143, 233, 390, 1156])
        self.assertEqual([w["22" + c] for c in "abcd"], [338, 586, 677, 2])
        self.assertEqual([r["11" + c] for c in "abcd"], [143, 233, 390, 1156])

    def test_form140_line_76(self):
        base = dict(filing_status="single", federal_agi="300000", reviewed=True)
        plain = compute_az140(**base)
        r = compute_az140(**base, form221={})
        self.assertEqual((r["form221"]["2"], r["76"]), (plain["46"], r["form221"]["30c"]))
        self.assertGreater(r["76"], 0)
        with self.assertRaises(ValueError):
            compute_az140(**base, form221={"line2": "5"})

    def test_screen_boxes(self):
        from taxora import entry_states
        r = entry_states.compute("AZ Form 140", {"filing_status": "single", "federal_agi": "300000", "reviewed": "1",
                                                 "form221.estimated_payments.a": "1000"})
        self.assertEqual((r["form221"]["12a"] >= 1000, r["76"]), (True, r["form221"]["30c"]))
