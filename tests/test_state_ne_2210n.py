"""Hand-checked tests for Nebraska 2025 Form 2210N (taxora/state_ne_2210n.py) and its link to Form 1040N line 56.

Form with instructions: f_2210N.pdf, pinned in data/ne-2025-sources-sha256.json. 8% a year, days / 365.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_ne_1040n import compute_1040n
from taxora.state_ne_2210n import compute_2210n


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form2210N(unittest.TestCase):
    def test_nothing_paid(self):
        # 8 = 90% of 10,000 = 9,000; 10 = 2,250 each, unpaid to April 15, 2026: 365, 304, 212, 90 days.
        r = compute_2210n(line1="10000")
        self.assertEqual([r[f"21{c}_1"] for c in "abcd"], [365, 304, 212, 90])
        # 2,250 x 8% = 180.00; x 304/365 = 149.92; x 212/365 = 104.55; x 90/365 = 44.38; total 478.85.
        self.assertEqual([r["22" + c] for c in "abcd"], [D("180.00"), D("149.92"), D("104.55"), D("44.38")])
        self.assertEqual(r["23"], 479)

    def test_payments_go_to_the_earliest_underpayment(self):
        # 7 = 110% of 6,000 = 6,600 < 9,000 -> 8 = 6,600, 10 = 1,650. (a) pays 650; (b) pays 2,650 on June 15,
        # which pays (a)'s 1,000 after 61 days: 1,000 x 8% x 61/365 = 13.37.
        r = compute_2210n(line1="10000", prior_year_tax="6000", prior_agi_over_limit=True,
                          estimated_payments=["650", "2650", "1650", "1650"])
        self.assertEqual((r["7"], r["17a"], r["14b"], r["15b"], r["17b"], r["18b"]), (6600, 1000, 1000, 1650, 0, 0))
        self.assertEqual((r["21a_1"], r["22a"], r["23"]), (61, D("13.37"), 13))

    def test_exceptions_and_january_31(self):
        self.assertIn("exception", compute_2210n(line1="5000", line5="4600"))
        self.assertIn("exception", compute_2210n(line1="50000", first_time_filer=True))
        self.assertIn("exception", compute_2210n(line1="50000", no_2024_liability=True))
        self.assertEqual(compute_2210n(line1="50000", line5="10000", prior_year_tax="9000")["23"], 0)  # 5 >= 8
        # Balance paid with a return filed by January 31: counted as paid January 15. (a) 275 days, (b) 214,
        # (c) 122, (d) 0: 2,250 x 8% x 611/365 = 301.32 -> 301.
        r = compute_2210n(line1="10000", balance_paid_by_january_31=True)
        self.assertEqual(([r[f"21{c}_1"] for c in "abc"], r["22d"], r["23"]), ([275, 214, 122], 0, 301))

    def test_farmer(self):
        # 25 = .667 x 9,000 = 6,003; 29 = the smaller of 6,003 and 5,000; unpaid January 15 to April 15:
        # 5,000 x 8% x 90/365 = 98.63.
        r = compute_2210n(line1="9000", farmer=True, prior_year_tax="5000")
        self.assertEqual((r["farmer"]["25"], r["farmer"]["29"], r["farmer"]["33"], r["23"]), (6003, 5000, D("98.63"), 99))
        self.assertIn("exception", compute_2210n(line1="9000", farmer=True, farmer_paid_by_march_1=True))

    def test_1040n_line_56(self):
        base = dict(filing_status="single", federal_agi="200000", exemptions=1, federal_tax_before_credits="40000", reviewed=True)
        plain = compute_1040n(**base)
        r = compute_1040n(**base, form2210n={})
        self.assertEqual((r["form2210n"]["1"], r["56"]), (plain["35"], r["form2210n"]["23"]))
        self.assertEqual(r["57"], plain["57"] + r["56"])
        with self.assertRaises(ValueError):
            compute_1040n(**base, penalty="5", form2210n={})

    def test_screen_boxes(self):
        from taxora import entry_states
        r = entry_states.compute("NE Form 1040N", {"filing_status": "single", "federal_agi": "200000", "exemptions": "1",
                                                   "federal_tax_before_credits": "40000", "reviewed": "1", "form2210n.estimated_payments.a": "1000"})
        self.assertEqual((r["form2210n"]["11a"] >= 1000, r["56"]), (True, r["form2210n"]["23"]))
