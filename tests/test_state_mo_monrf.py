"""Hand-checked tests for Missouri 2025 Form MO-NRF (taxora/state_mo_monrf.py) and its link to Form MO-1041.

Source (data/mo-2025-sources-sha256.json): MO-NRF_2025.pdf.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from test_state_mo_schedules import keys as run

PART1 = {"1": {"f": "50000"}, "5": {"f": "50000", "m": "50000"}, "12": {"f": "2000", "m": "1000"}}


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class MONRFTests(unittest.TestCase):
    def test_nonresident_trust(self):
        from taxora.state_mo_monrf import compute_monrf
        # 23 = 100,000 - 2,000 = 98,000; 24 = 50,000 - 1,000 = 49,000; Part 3 percent 50%; 5b 20,000 -> 10,000.
        # Additions 1,000. A 40% beneficiary: column 5 = 400, column 6 = 19,600; the trust keeps 600 and 29,400.
        # Part 5: 5 = 30,000; 6 = 10,000; 8 = 100 x 50% = 50; 9 = 19,950.
        r = compute_monrf(part1=PART1, additions="1000", form5802_line5b="20000", percents=["40"], federal_exemption="100")
        self.assertEqual((r["23"], r["24"], r["P2_3"], r["P3_2"], r["P3_3"]), (98000, 49000, 1000, D("0.50"), 10000))
        self.assertEqual((r["P4_a_5"], r["P4_a_6"], r["P4_estate_4"], r["P4_estate_5"], r["P4_estate_6"]),
                         (400, 19600, 60, 600, 29400))
        self.assertEqual((r["P5_5"], r["P5_6"], r["P5_8"], r["P5_9"]), (30000, 10000, 50, 19950))

    def test_whole_percent_and_subtractions(self):
        from taxora.state_mo_monrf import compute_monrf
        # 24 / 23 = 33,335 / 100,000 = 33.335% -> 33%. Subtractions 500: Part 2 line 3 = -500, all to the trust.
        r = compute_monrf(part1={"1": {"f": "66665"}, "2a": {"f": "33335", "m": "33335"}}, subtractions="500",
                          form5802_line5b="9000")
        self.assertEqual((r["P3_2"], r["P3_3"], r["P2_3"], r["P5_2"], r["P5_9"]), (D("0.33"), 2970, -500, -500, 29865))
        with self.assertRaises(ValueError):
            compute_monrf(part1={"9": {"f": "1"}})
        with self.assertRaises(ValueError):
            compute_monrf(percents=["60", "50"])

    def test_mo1041_line_10(self):
        from taxora.state_mo_fiduciary import compute
        from taxora.state_mo_1040 import tax
        r = compute(nonresident=True, beneficiary_percents="40",
                    monrf={"part1": PART1, "additions": "1000", "form5802_line5b": "20000", "federal_exemption": "100"},
                    reviewed=True)
        self.assertEqual((r["10"], r["11"]), (19950, tax("19950")))
        with self.assertRaises(ValueError):
            run(compute, nonresident=True, line_m10=5, monrf={})
        with self.assertRaises(ValueError):
            run(compute, monrf={})
