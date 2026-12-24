"""Hand-checked tests for Massachusetts 2025 Form M-2210 (taxora/state_ma_m2210.py) and its link to Forms 1 and 1-NR/PY.

Form and instructions: ma-m2210.pdf (pinned in data/ma-2025-sources-sha256.json). Rate 8% a year, days / 365.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_ma_form1 import compute_ma1
from taxora.state_ma_form1nr import compute_1nrpy
from taxora.state_ma_m2210 import compute_m2210


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class M2210(unittest.TestCase):
    def test_nothing_paid(self):
        # 1 = 10,000; 4 = 8,000; 6 = 8,000; 8 = 2,000 each; all unpaid until April 15, 2026.
        r = compute_m2210(line1="10000")
        self.assertEqual((r["4"], r["6"], r["8a"], r["13d"]), (8000, 8000, 2000, 2000))
        # Column (a): 365 days = 76 + 92 + 92 + 105; 2,000 x 8% = 160 a year.
        self.assertEqual([r[f"{k}a_1"] for k in ("15", "16", "17", "18", "19")], [365, 76, 92, 92, 105])
        # 160 x 76/365 = 33.32; x 92/365 = 40.33 (twice); x 105/365 = 46.03.
        self.assertEqual([r[k + "a"] for k in ("20", "21", "22", "23")], [D("33.32"), D("40.33"), D("40.33"), D("46.03")])
        # (b) 304 days: 6.58 + 40.33 + 40.33 + 46.03 = 133.27; (c) 212 days: 6.58 + 40.33 + 46.03 = 92.94;
        # (d) 90 days: 39.45. Total 160.01 + 133.27 + 92.94 + 39.45 = 425.67 -> 426.
        self.assertEqual(r["15b_1"], 304)
        self.assertEqual(r["15c_1"], 212)
        self.assertEqual(r["23d"], D("39.45"))
        self.assertEqual(r["24"], 426)

    def test_overpayment_pays_the_earlier_underpayment(self):
        # 8 = 2,000 each. Column (a) pays 1,000; column (b) pays 3,000 on June 15, which pays (a)'s 1,000 after 61 days.
        r = compute_m2210(line1="10000", estimated_payments=["1000", "3000", "2000", "2000"])
        self.assertEqual((r["13a"], r["12b"], r["10c"], r["12d"]), (1000, 1000, 1000, 1000))
        self.assertEqual((r["14a_1"].isoformat(), r["16a_1"]), ("2025-06-15", 61))
        # 1,000 x 61/365 x 8% = 13.37.
        self.assertEqual((r["20a"], r["24"]), (D("13.37"), 13))

    def test_prior_year_tax_and_later_payment(self):
        # 4 = 9,600, 5 = 6,000 -> 6 = 6,000, 8 = 1,500. Withholding 2,000 is 500 a quarter; estimates 1,000 each,
        # except (c), paid on October 15, 2025 (30 days late: 15 in line 17, 15 in line 18).
        r = compute_m2210(line1="12000", withholding="2000", prior_year_tax="6000",
                          estimated_payments=["1000", "1000", "0", "1000"], later_payments=[["2025-10-15", "1000"]])
        self.assertEqual((r["6"], r["8c"], r["9c"], r["13c"]), (6000, 1500, 500, 1000))
        self.assertEqual((r["15c_1"], r["17c_1"], r["18c_1"]), (30, 15, 15))
        # 1,000 x 15/365 x 8% = 3.29, twice: 6.58 -> 7.
        self.assertEqual((r["21c"], r["22c"], r["24"]), (D("3.29"), D("3.29"), 7))

    def test_400_exception(self):
        r = compute_m2210(line1="5000", withholding="4600")
        self.assertEqual((r["24"], "exception" in r), (0, True))
        self.assertNotIn("13a", r)

    def test_refusals(self):
        with self.assertRaises(ValueError):
            compute_m2210(line1="10000", farmer=True)
        with self.assertRaises(ValueError):
            compute_m2210(line1="10000", later_payments=[["2026-05-01", "100"]])
        with self.assertRaises(ValueError):
            compute_m2210(line1="10000", withholding="1000", withheld=["100", "100", "100", "100"])
        # A farmer: 4 = 9,000 x 66.67% = 6,000; the whole 6,000 due in (d), unpaid 90 days: 6,000 x 90/365 x 8% = 118.36.
        farmer = compute_m2210(line1="9000", farmer=True, annualized_line31={"d": "6000"})
        self.assertEqual((farmer["4"], farmer["8a"], farmer["8d"], farmer["23d"], farmer["24"]), (6000, 0, 6000, D("118.36"), 118))

    def test_form1_and_1nrpy_take_the_penalty(self):
        base = dict(filing_status="single", wages="200000", reviewed=True)
        plain = compute_ma1(**base)
        r = compute_ma1(**base, m2210={"prior_year_tax": "20000"})
        self.assertEqual(r["m2210"]["1"], plain["28"])
        self.assertEqual(r["m2210_penalty"], r["m2210"]["24"])
        self.assertGreater(r["m2210_penalty"], 0)
        with self.assertRaises(ValueError):
            compute_ma1(**base, m2210={"line1": "5"})
        nr = compute_1nrpy(filing_status="single", residency="nonresident", federal_income="200000", federal_agi="200000",
                           wages="200000", m2210={}, reviewed=True)
        self.assertEqual(nr["m2210"]["1"], nr["32a"] + nr["32b"])
        self.assertEqual(nr["m2210_penalty"], nr["m2210"]["24"])


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class M2210Boxes(unittest.TestCase):
    def test_screen_boxes_reach_the_form(self):
        from taxora import entry_states
        r = entry_states.compute("MA Form 1", {"filing_status": "single", "wages": "200000", "reviewed": "1",
                                               "m2210.prior_year_tax": "20000", "m2210.estimated_payments.a": "500",
                                               "m2210.later_payments.1.date": "2025-05-15", "m2210.later_payments.1.amount": "100"})
        self.assertEqual((r["m2210"]["9a"], r["m2210_penalty"]), (500, r["m2210"]["24"]))
