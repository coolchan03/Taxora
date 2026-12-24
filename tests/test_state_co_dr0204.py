"""Hand-checked tests for Colorado 2025 Form DR 0204 (taxora/state_co_dr0204.py) and its link to DR 0104 line 46.

Sources: DR0204_2025.pdf and the Individual Income Tax Guide (January 2026), pinned in data/co-2025-sources-sha256.json.
Rates 12% in 2025 and 11% in 2026, days / 365; due dates April 15, June 16 (June 15 is a Sunday), September 15, 2025
and January 15, 2026.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_co_0104 import compute_dr0104
from taxora.state_co_dr0204 import compute_dr0204


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class DR0204(unittest.TestCase):
    def test_nothing_paid(self):
        # 4(b) = 70% of 10,000 = 7,000 = 6; 7 = 1,750 each, unpaid to April 15, 2026.
        r = compute_dr0204(line1="10000")
        self.assertEqual((r["3"], r["6"], r["7a"]), (9000, 7000, 1750))
        # (a) 260 days in 2025: 1,750 x 12% x 260/365 = 149.59; 105 days in 2026: x 11% x 105/365 = 55.38.
        self.assertEqual((r["14a_1"], r["15a"], r["17a_1"], r["18a"]), (260, D("149.59"), 105, D("55.38")))
        # (b) 198 days: 113.92; (c) 107 days: 61.56; (d) 90 days in 2026 only: 47.47. Total 538.68 -> 539.
        self.assertEqual((r["14b_1"], r["15b"], r["14c_1"], r["15c"], r["17d_1"], r["18d"]),
                         (198, D("113.92"), 107, D("61.56"), 90, D("47.47")))
        self.assertNotIn("15d", r)
        self.assertEqual(r["19"], 539)

    def test_prior_year_and_payments(self):
        # 5(a) 6,000 + 10% (AGI over $150,000) = 6,600 < 7,000 -> 6 = 6,600, 7 = 1,650. Withholding 2,000: 500 a quarter.
        # (a) pays 1,150 + 500; (c) paid October 15, 2025: 1,150 + 500 = 1,650 covers (c)'s 1,150 after 30 days.
        r = compute_dr0204(line1="10000", withholding="2000", prior_year_tax="6000", prior_agi_over_limit=True,
                           estimated_payments=["1150", "1150", "0", "1150"], later_payments=[["2025-10-15", "1150"]])
        self.assertEqual((r["5c"], r["6"], r["7c"], r["9c"], r["12c"]), (6600, 6600, 1650, 500, 1150))
        # 1,150 x 12% x 30/365 = 11.34; nothing in 2026.
        self.assertEqual((r["14c_1"], r["15c"], r["17c_1"], r["18c"], r["19"]), (30, D("11.34"), 0, D("0.00"), 11))

    def test_overpayment_carries_and_pays_earlier(self):
        # 7 = 1,750. (a) pays 750; (b) pays 2,750 on June 16, paying (a)'s 1,000 after 62 days: 1,000 x 12% x 62/365 = 20.38.
        r = compute_dr0204(line1="10000", estimated_payments=["750", "2750", "1750", "1750"])
        self.assertEqual((r["12a"], r["12b"], r["10c"]), (1000, -1000, 1000))
        self.assertEqual((r["13a_1"].isoformat(), r["14a_1"], r["15a"], r["19"]), ("2025-06-16", 62, D("20.38"), 20))

    def test_exceptions_and_farmer(self):
        self.assertIn("exception", compute_dr0204(line1="2000", withholding="1000"))  # 2,000 - 1,000 - 1,000 = 0
        self.assertIn("exception", compute_dr0204(line1="20000", farmer=True, farmer_filed_by_march_1=True))
        self.assertIn("exception", compute_dr0204(line1="20000", no_2024_liability=True))
        # The farmer box: 4(b) = 50% = 10,000, all due January 15: 10,000 x 11% x 90/365 = 271.23.
        r = compute_dr0204(line1="20000", farmer=True)
        self.assertEqual((r["4b"], r["7a"], r["7d"], r["18d"], r["19"]), (10000, 0, 10000, D("271.23"), 271))
        # Filed and paid by January 31: no penalty in the January 15 column.
        self.assertEqual(compute_dr0204(line1="20000", farmer=True, paid_by_january_31=True)["19"], 0)

    def test_annualization(self):
        # 21 = 20,000, 40,000, 80,000, 160,000: 23 = 80,000, 96,000, 120,000, 160,000; 24 = 3,520, 4,224, 5,280, 7,040;
        # 26 = 616; 1,478 - 616 = 862; 2,772 - 1,478 = 1,294; 4,928 - 2,772 = 2,156.
        r = compute_dr0204(line1="7040", annualized_line21=["20000", "40000", "80000", "160000"])
        self.assertEqual([r["7" + c] for c in "abcd"], [616, 862, 1294, 2156])
        with self.assertRaises(ValueError):
            compute_dr0204(line1="7040", annualized_line21=["160000", "0", "0", "0"])

    def test_dr0104_line_46(self):
        base = dict(filing_status="single", federal_taxable_income="200000", federal_agi="200000", reviewed=True)
        plain = compute_dr0104(**base)
        r = compute_dr0104(**base, dr0204={})
        self.assertEqual((r["dr0204"]["1"], r["46"]), (plain["23"], r["dr0204"]["19"]))
        self.assertEqual(r["47"], plain["47"] + r["46"])
        with self.assertRaises(ValueError):
            compute_dr0104(**base, estimated_tax_penalty="5", dr0204={})

    def test_screen_boxes(self):
        from taxora import entry_states
        key = next(k for k in entry_states.FORMS if k.startswith("CO") and "0104" in k and "PN" not in k)
        r = entry_states.compute(key, {"filing_status": "single", "federal_taxable_income": "200000",
                                       "federal_agi": "200000", "reviewed": "1", "dr0204.estimated_payments.a": "1000"})
        self.assertEqual((r["dr0204"]["8a"], r["46"]), (1000, r["dr0204"]["19"]))
