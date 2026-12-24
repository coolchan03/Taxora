"""Hand-checked tests for New York 2025 Form IT-2105.9 (taxora/state_ny_it2105_9.py).

Sources (data/ny-2025-sources-sha256.json): it2105_9_2025_fill_in.pdf and it2105_9i_2025.pdf (Schedule B Examples 1-3).
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope

BASE = dict(line1="30000", prior_year_tax="20000")


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class IT21059Tests(unittest.TestCase):
    def test_factors(self):
        from taxora.state_ny_it2105_9 import factor
        # The printed factors and the instructions' example (85 days: .2328 x 9.5% = .02211).
        self.assertEqual([factor(d) for d in (61, 92, 107, 15, 90, 85, 21, 11)],
                         [D(x) for x in (".01587", ".02394", ".02784", ".00389", ".02341", ".02211", ".00546", ".00285")])

    def test_short_method(self):
        from taxora.state_ny_it2105_9 import compute_it2105_9
        # 12 = 30,000; 13 = 27,000; 17 = 20,000; withheld 4,000: 21 = 16,000; 22 = 16,000 x .06313 = 1,010.08 -> 1,010;
        # paid 7 days early: 23 = 16,000 x 7 x .00026 = 29.12 -> 29; 24 = 981.
        r = compute_it2105_9(withholding="4000", short_method={"days_paid_early": "7"}, **BASE)
        self.assertEqual((r["13"], r["17"], r["21"], r["22"], r["23"], r["24"]), (27000, 20000, 16000, 1010, 29, 981))
        self.assertEqual(compute_it2105_9(line1="1000", withholding="800", short_method={})["penalty"], 0)

    def test_schedule_b_examples(self):
        from taxora.state_ny_it2105_9 import compute_it2105_9
        # 25 = 5,000 a quarter. Example 1: nothing paid until June 15: 5,000 x .01587 = 79.35 -> 79.
        r = compute_it2105_9(regular_method={"payments": [["2025-06-15", "10000"], ["2025-09-15", "5000"],
                                                          ["2026-01-15", "5000"]]}, **BASE)
        self.assertEqual((r["30A"], r["26B"], r["28B"], r["30B"], r["32"], r["39"]), (5000, 10000, 5000, 0, 79, 79))
        # Example 2: 5,000 paid on May 6: 21 days, .00546 -> 27.30 -> 27.
        r = compute_it2105_9(regular_method={"payments": [["2025-05-06", "5000"], ["2025-06-15", "5000"],
                                                          ["2025-09-15", "5000"], ["2026-01-15", "5000"]]}, **BASE)
        self.assertEqual((r["BA_1_factor"], r["32"], r["39"]), (D(".00546"), 27, 27))
        # Example 3: 3,000 on April 26 (.00285, 8.55) and the rest on June 15 (2,000 x .01587 = 31.74): 40.29 -> 40.
        r = compute_it2105_9(regular_method={"payments": [["2025-04-26", "3000"], ["2025-06-15", "7000"],
                                                          ["2025-09-15", "5000"], ["2026-01-15", "5000"]]}, **BASE)
        self.assertEqual((r["BA_1_factor"], r["BA_2_factor"], r["32"]), (D(".00285"), D(".01587"), 40))

    def test_third_period_across_year_end(self):
        from taxora.state_ny_it2105_9 import compute_it2105_9
        # Column C short 1,000, paid January 10, 2026: .02784 + 10 days (.0273 x 9.5% = .00259) = .03043 -> 30.43 -> 30.
        r = compute_it2105_9(regular_method={"payments": [["2025-04-15", "5000"], ["2025-06-15", "5000"],
                                                          ["2025-09-15", "4000"], ["2026-01-10", "1000"],
                                                          ["2026-01-15", "5000"]]}, **BASE)
        self.assertEqual((r["30C"], r["BC_1_factor"], r["36"], r["30D"], r["39"]), (1000, D(".03043"), 30, 0, 30))

    def test_it201_line_81(self):
        from taxora.state_ny_it201 import compute_it201
        r = compute_it201(filing_status="single", federal_agi="200000", state_withholding="3000",
                          it2105_9={"prior_year_tax": "20000", "short_method": {}}, reviewed=True)
        s = r["it2105_9"]
        seventeen = min((r["61"] * D("0.9")).quantize(D(1)), D(20000))
        self.assertEqual((s["1"], s["14"], s["17"]), (r["61"], 3000, seventeen))
        self.assertEqual((r["81"], r["81-82"]), (((seventeen - 3000) * D("0.06313")).quantize(D(1)), s["penalty"]))
        with self.assertRaises(ValueError):
            compute_it201(filing_status="single", federal_agi="200000", penalties="5", it2105_9={}, reviewed=True)
