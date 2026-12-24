"""Hand-checked tests for Wisconsin 2025 Schedule U (taxora/state_wi_schedule_u.py).

Sources (data/wi-2025-sources-sha256.json): 2025-ScheduleU.pdf and 2025-ScheduleU-Inst.pdf (the carryforward and
carryback examples).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleUTests(unittest.TestCase):
    def test_short_method(self):
        from taxora.state_wi_schedule_u import compute_schedule_u
        # Net tax 10,000, withheld 2,000, 2024 tax 8,000: 4 = 9,000, 8 = 8,000; 12 = 6,000; 13 = 6,000 x .0798 = 478.80
        # -> 479; paid 10 days early: 14 = 6,000 x 10 x .0003287 = 19.72 -> 20; 15 = 459.
        r = compute_schedule_u(net_tax="10000", withholding="2000", prior_year_tax="8000",
                               short_method={"days_paid_early": "10"})
        self.assertEqual((r["4"], r["6"], r["8"], r["12"], r["13"], r["14"], r["15"]), (9000, 8000, 8000, 6000, 479, 20, 459))
        # Under $500 after withholding: no interest.
        self.assertEqual(compute_schedule_u(net_tax="10000", withholding="9600", short_method={})["interest"], 0)

    def test_carryback_example(self):
        from taxora.state_wi_schedule_u import compute_schedule_u
        # The instructions' carryback example: 500 short in (a), (b) and (c), 1,200 over in (d). 22 = 200, 500, 500.
        # Line 27, paid on Jan. 15, 2026: (c) 122 days x 12% x 500 = 20.05; (b) 213 days x 500 = 35.01; (a) 275 days x
        # 200 = 18.08. Line 24 (a) = 300 to April 15, 2026 (365 days) = 36.00. Total 109.14 -> 109.
        r = compute_schedule_u(net_tax="10000", prior_year_tax="4000",
                               regular_method={"estimated_payments": ["500", "500", "500", "2200"]})
        self.assertEqual((r["16a"], r["20a"], r["21d"], r["22a"], r["22b"], r["22c"], r["24a"]), (1000, 500, 1200, 200, 500, 500, 300))
        self.assertEqual((r["27c"], r["27b"], r["27a"], r["28a"], r["29"]), (D("20.05"), D("35.01"), D("18.08"), D("36.00"), 109))

    def test_carryforward_examples(self):
        from taxora.state_wi_schedule_u import compute_schedule_u
        # Carryforward: 1,000 over in (a) covers 400 in each of (b) and (c) and 200 of (d).
        r = compute_schedule_u(net_tax="10000", prior_year_tax="2400",
                               regular_method={"estimated_payments": ["1600", "200", "200", "200"]})
        self.assertEqual((r["21a"], r["23b"], r["23c"], r["23d"], r["24d"]), (1000, 400, 400, 200, 200))
        # Both: (a) and (c) 500 over, (b) and (d) 600 short: 500 forward to (b), 100 back from (c) to (b), 400 forward to (d).
        r = compute_schedule_u(net_tax="10000", prior_year_tax="4000",
                               regular_method={"estimated_payments": ["1500", "400", "1500", "400"]})
        self.assertEqual((r["23b"], r["22b"], r["23d"], r["24b"], r["24d"]), (500, 100, 400, 0, 200))
        # A late payment of 200 on Feb. 14, 2026 goes on line 22 of (d).
        r = compute_schedule_u(net_tax="10000", prior_year_tax="4000",
                               regular_method={"estimated_payments": ["1000", "1000", "1000", "800"],
                                               "late_payments": [["2026-02-14", "200"]]})
        self.assertEqual((r["22d"], r["25d_1"], r["27d"], r["24d"], r["29"]), (200, 30, D("1.97"), 0, 2))

    def test_form1_line_44(self):
        from taxora.state_wi_form1 import compute_form1
        # Single, federal AGI 120,000, 1,000 withheld, no 2024 return: 8 = 90% of line 22; short method, nothing else paid.
        r = compute_form1(filing_status="single", federal_agi="120000", exemptions=1, withholding="1000", use_tax="0",
                          schedule_u={"short_method": {}}, reviewed=True)
        s = r["schedule_u"]
        eight = (r["22"] * D("0.9")).quantize(D(1))
        self.assertEqual((s["1"], s["5"], s["8"], s["12"]), (r["22"], 1000, eight, eight - 1000))
        self.assertEqual((s["15"], r["44"]), (((eight - 1000) * D("0.0798")).quantize(D(1)), s["15"]))
        with self.assertRaises(ValueError):
            compute_form1(filing_status="single", federal_agi="120000", exemptions=1, use_tax="0", underpayment_interest="5",
                          schedule_u={"short_method": {}}, reviewed=True)
