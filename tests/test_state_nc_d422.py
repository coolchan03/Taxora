"""Hand-checked tests for North Carolina 2025 Form D-422 (taxora/state_nc_d422.py) and its link to Form D-400 line 26e.

Form with instructions: 2025-d422.pdf (D-422 Web 12-25), pinned in data/nc-2025-sources-sha256.json. Rate .07, days / 365.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_nc_d400 import compute_d400
from taxora.state_nc_d422 import compute_d422


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class D422(unittest.TestCase):
    def test_nothing_paid(self):
        # 3 = 10,000; 4 = 9,000 = 8; 16 = 2,250 each, unpaid to 4/15/26: 365, 304, 212 and 90 days (the instructions' maximums).
        r = compute_d422(line1="10000")
        self.assertEqual([r[f"25{c}_1"] for c in "abcd"], [365, 304, 212, 90])
        # 2,250 x .07 = 157.50; x 304/365 = 131.18; x 212/365 = 91.48; x 90/365 = 38.84; total 419.00.
        self.assertEqual([r["26" + c] for c in "abcd"], [D("157.50"), D("131.18"), D("91.48"), D("38.84")])
        self.assertEqual(r["27"], 419)

    def test_short_method(self):
        # 12 = 9,000 - 2,000 withheld = 7,000; 13 = 7,000 x .04655 = 325.85 -> 326; paid 30 days early: 7,000 x 30 x .00019 = 39.9 -> 40.
        r = compute_d422(line1="10000", line5="2000", short_method={"days_paid_early": 30})
        self.assertEqual((r["12"], r["13"], r["14"], r["15"]), (7000, 326, 40, 286))
        with self.assertRaises(ValueError):
            compute_d422(line1="10000", short_method={"estimated_payments": "1000"})

    def test_payments_applied_to_the_earliest_underpayment(self):
        # 7 = 6,000 -> 8 = 6,000, 16 = 1,500. Column (a) pays 500; (b) pays 2,500 on 6/15, which pays (a)'s 1,000 after 61 days.
        r = compute_d422(line1="10000", prior_year_tax="6000",
                         regular_method={"estimated_payments": {"a": "500", "b": "2500", "c": "1500", "d": "1500"}})
        self.assertEqual((r["23a"], r["21b"], r["23b"], r["24b"]), (1000, 1500, 0, 0))
        self.assertEqual((r["25a_1"], r["26a"], r["27"]), (61, D("11.70"), 12))  # 1,000 x 61/365 x .07 = 11.699

    def test_later_payment(self):
        # Column (c) paid 30 days late on 10/15/25: 1,500 x 30/365 x .07 = 8.63; it counts on line 17 of column (d).
        r = compute_d422(line1="10000", prior_year_tax="6000",
                         regular_method={"estimated_payments": ["1500", "1500", "0", "1500"],
                                         "later_payments": [["2025-10-15", "1500"]]})
        self.assertEqual((r["23c"], r["17d"], r["25c_1"], r["26c"], r["27"]), (1500, 3000, 30, D("8.63"), 9))

    def test_exceptions(self):
        self.assertIn("exception", compute_d422(line1="5000", line5="4100"))
        self.assertIn("exception", compute_d422(line1="50000", no_2024_liability=True))
        self.assertIn("exception", compute_d422(line1="50000", farmer=True, farmer_paid_by_march_1=True))
        self.assertEqual(compute_d422(line1="50000", line5="10000", prior_year_tax="9000")["penalty"], 0)  # 5 >= 8

    def test_d400_line_26e(self):
        base = dict(filing_status="single", federal_agi="200000", reviewed=True)
        plain = compute_d400(**base)
        r = compute_d400(**base, d422={})
        self.assertEqual((r["d422"]["1"], r["line26e"]), (plain["line15"], r["d422"]["27"]))
        self.assertEqual(r["line27"], plain["line27"] + r["line26e"])
        with self.assertRaises(ValueError):
            compute_d400(**base, underpayment_interest="5", d422={})

    def test_screen_boxes(self):
        from taxora import entry_states
        key = next(k for k in entry_states.FORMS if k.startswith("NC") and "D-400" in k)
        r = entry_states.compute(key, {"filing_status": "single", "federal_agi": "200000", "reviewed": "1",
                                       "d422.regular_method.estimated_payments.a": "1000"})
        self.assertEqual((r["d422"]["17a"], r["line26e"]), (1000, r["d422"]["27"]))
