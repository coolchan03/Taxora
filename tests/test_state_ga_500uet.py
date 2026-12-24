"""Hand-checked tests for Georgia 2025 Form 500 UET (taxora/state_ga_500uet.py) and its link to Form 500 line 42.

Form and instructions: ga-500uet.pdf (Rev. 07/15/25), pinned in data/ga-2025-sources-sha256.json. 9% a year, days / 365.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_ga_500uet import compute_500uet
from taxora.state_ga_form500_return import compute_ga500


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class Form500UET(unittest.TestCase):
    def test_nothing_paid(self):
        # 5 = 70% of 10,000 = 7,000; 8 = 1,750 each; unpaid to April 15, 2026: 365, 303 (from June 16), 212 and 90 days.
        r = compute_500uet(line1="10000")
        self.assertEqual([r[f"19{c}_1"] for c in "abcd"], [365, 303, 212, 90])
        # 1,750 x 9% = 157.50; x 303/365 = 130.75; x 212/365 = 91.48; x 90/365 = 38.84; total 418.57.
        self.assertEqual([r["20" + c] for c in "abcd"], [D("157.50"), D("130.75"), D("91.48"), D("38.84")])
        self.assertEqual(r["21"], 419)

    def test_prior_year_and_a_late_payment(self):
        # 6 = 1,000 (2024 tax 4,000 / 4) < 7 = 1,750, so 8 = 1,000. Column (b) paid 30 days late on July 16:
        # 1,000 x 9% x 30/365 = 7.40.
        r = compute_500uet(line1="10000", prior_year_tax="4000", estimated_payments=["1000", "0", "1000", "1000"],
                           later_payments=[["2025-07-16", "1000"]])
        self.assertEqual((r["8b"], r["10b"], r["12b"], r["10c"], r["19b_1"], r["20b"], r["21"]),
                         (1000, 0, 1000, 0, 30, D("7.40"), 7))

    def test_overpayment_carries_forward(self):
        # Instruction E: (a) pays 3,500 against 1,750, so 10(b) = 1,750 and nothing is underpaid.
        r = compute_500uet(line1="10000", estimated_payments=["3500", "0", "1750", "1750"])
        self.assertEqual((r["10b"], r["12b"], r["21"]), (1750, 0, 0))

    def test_exceptions(self):
        # Exception 3 with no income by August 31: A-C met; D: 1,750 x 9% x 90/365 = 38.84.
        r = compute_500uet(line1="10000", exception3_tax=["0", "0", "0"])
        self.assertEqual((r["17a"], r["17c"], r["20d"], r["21"]), ("Exception 3", "Exception 3", D("38.84"), 39))
        # Exception 2: 70% x 25%, 50%, 75% of 1,000, 2,000, 3,000 = 175, 700, 1,575, met by those payments.
        r = compute_500uet(line1="10000", estimated_payments=["175", "525", "875", "0"],
                           exception2_tax=["1000", "2000", "3000"])
        self.assertEqual(([r["15" + c] for c in "abc"], r["17a"], r["17c"]), ([175, 700, 1575], "Exception 2", "Exception 2"))
        # Exception 1: 4,000 spread over four installments, 1,000, 2,000, 3,000, 4,000; met by 1,000 a quarter.
        r = compute_500uet(line1="10000", estimated_payments=["1000"] * 4, exception1_tax="4000")
        self.assertEqual(([r["14" + c] for c in "abcd"], r["21"]), ([1000, 2000, 3000, 4000], 0))
        self.assertIn("exception", compute_500uet(line1="10000", estate_exception=True))

    def test_installments_and_january_31(self):
        r = compute_500uet(line1="10000", installments=2)
        self.assertEqual([r["8" + c] for c in "abcd"], [0, 0, 3500, 3500])
        # Balance paid by January 31: counted as paid January 15, 2026. (a) 275 days: 118.66; (b) 213: 91.91;
        # (c) 122: 52.64; (d) 0. Total 263.21.
        r = compute_500uet(line1="10000", balance_paid_by_january_31=True)
        self.assertEqual(([r["20" + c] for c in "abcd"], r["21"]),
                         ([D("118.66"), D("91.91"), D("52.64"), D("0.00")], 263))
        with self.assertRaises(ValueError):
            compute_500uet(line1="10000", installments=0)

    def test_farmer(self):
        # Instruction G: 66 2/3% of 9,000 = 6,000 unpaid January 15 to April 15 (90 days): 6,000 x 9% x 90/365 = 133.15.
        r = compute_500uet(line1="9000", farmer=True)
        self.assertEqual((r["farmer"]["2"], r["farmer"]["5"], r["farmer"]["6"], r["21"]), (6000, 90, D("133.15"), 133))
        self.assertIn("exception", compute_500uet(line1="9000", farmer=True, farmer_paid_by_march_1=True))

    def test_form500_line_42(self):
        base = dict(filing_status="single", federal_agi="150000", reviewed=True)
        plain = compute_ga500(**base)
        r = compute_ga500(**base, form500uet={})
        self.assertEqual((r["500uet"]["1"], r["42"]), (plain["16"], r["500uet"]["21"]))
        self.assertEqual(r["45"], plain["45"] + r["42"])
        with self.assertRaises(ValueError):
            compute_ga500(**base, estimated_tax_penalty="5", form500uet={})

    def test_screen_boxes(self):
        from taxora import entry_states
        r = entry_states.compute("GA Form 500", {"filing_status": "single", "federal_agi": "150000", "reviewed": "1",
                                                 "form500uet.estimated_payments.a": "1000"})
        self.assertEqual((r["500uet"]["9a"] >= 1000, r["42"]), (True, r["500uet"]["21"]))
