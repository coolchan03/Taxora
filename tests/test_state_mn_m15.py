"""Hand-checked tests for Minnesota 2025 Schedule M15 (taxora/state_mn_m15.py).

Source (data/mn-2025-sources-sha256.json): m15-25.pdf.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class M15Tests(unittest.TestCase):
    def test_short_method(self):
        from taxora.state_mn_m15 import compute_m15
        # Tax 10,000, withholding 2,000, 2024 tax 8,000: 4 = 9,000; 6 = 8,000; estimated 1,000 -> 9 = 5,000;
        # 10 = 100; paid 30 days early: 11 = 5,000 x 30 x .000192 = 28.80 -> 29; 12 = 71.
        r = compute_m15(m1_line17="10000", m1_lines_20_22="2000", prior_year_tax="8000",
                        short_method={"estimated_payments": "1000", "days_paid_early": "30"})
        self.assertEqual((r["3"], r["4"], r["6"], r["9"], r["10"], r["11"], r["12"], r["penalty"]),
                         (8000, 9000, 8000, 5000, 100, 29, 71, 71))
        # 2024 federal AGI over $150,000: 5 = 110% of 8,000 = 8,800.
        r = compute_m15(m1_line17="10000", m1_lines_20_22="2000", prior_year_tax="8000", prior_agi_over_150000=True,
                        short_method={})
        self.assertEqual((r["5"], r["6"], r["9"], r["12"]), (8800, 8800, 6800, 136))
        # Under $500 due: no penalty.
        self.assertEqual(compute_m15(m1_line17="10000", m1_lines_20_22="9600", short_method={})["penalty"], 0)

    def test_regular_method(self):
        from taxora.state_mn_m15 import compute_m15
        # 6 = 9,000 (no 2024 return); 13 = 2,250 a column. Column A nothing paid: 16 = 2,250, paid with the June 16
        # payment of 4,500, whose 2,250 overpayment first makes up column A. 18 = 62 days; 21 = 2,250 x 62 / 365 x 7%
        # = 26.75 -> 27. Columns C and D are paid exactly. Penalty 27.
        r = compute_m15(m1_line17="10000", m1_lines_20_22="0",
                        regular_method={"credits": ["0", "4500", "2250", "2250"],
                                        "paid": ["2025-06-16", "2026-04-15", "2026-04-15", "2026-04-15"]})
        self.assertEqual((r["13A"], r["16A"], r["18A"], r["21A"], r["15B"], r["14C"], r["16C"], r["22"]),
                         (2250, 2250, 62, 27, 2250, 2250, 0, 27))
        # A farmer puts all of line 6 (66.7% of 10,000 = 6,670) in column D, paid on Jan. 31, 2026 (16 days): 6,670 x
        # 16 / 365 x 7% = 20.47 -> 20.
        r = compute_m15(m1_line17="10000", m1_lines_20_22="0", farmer=True,
                        regular_method={"paid": ["2026-04-15", "2026-04-15", "2026-04-15", "2026-01-31"]})
        self.assertEqual((r["6"], r["13A"], r["13D"], r["21D"], r["22"]), (6670, 0, 6670, 20, 20))
        with self.assertRaises(ValueError):
            compute_m15(m1_line17="10000", m1_lines_20_22="0", regular_method={"paid": ["2025-01-01"] * 4})

    def test_form_m1_line_27(self):
        from taxora.state_mn_m1 import compute_m1
        # Line 17 tax with 10,000 withheld and 2024 tax 20,000: 6 = 90% of line 17; short method, no estimates.
        r = compute_m1(filing_status="single", federal_agi="300000", itemized_deductions="20000", withholding="10000",
                       m15={"prior_year_tax": "20000", "short_method": {}}, reviewed=True)
        s = r["schedule_m15"]
        six = min((r["17"] * D("0.9")).quantize(D(1)), D(20000))
        self.assertEqual((s["1"], s["2"], s["6"], r["27"]), (r["17"], 10000, six, ((six - 10000) * D("0.02")).quantize(D(1))))
        with self.assertRaises(ValueError):
            compute_m1(filing_status="single", federal_agi="1", penalty_m15="5", m15={"short_method": {}}, reviewed=True)
