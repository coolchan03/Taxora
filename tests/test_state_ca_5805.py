"""Hand-checked tests for California 2025 form FTB 5805 (taxora/state_ca_5805.py).

Sources (data/ca-2025-sources-sha256.json): 2025-5805.pdf and 2025-5805-instructions.html (rates 8% to 6/30/25 and 7%
from 7/1/25; installments 30%, 40%, 0 and 30%).
"""
import unittest

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class FTB5805Tests(unittest.TestCase):
    def test_short_method(self):
        from taxora.state_ca_5805 import compute_5805
        # Tax 10,000, withheld 2,000, 2024 tax 8,000: 6 = 8,000; 10 = 6,000; 11 = 6,000 x .05028767 = 301.73 -> 302.
        r = compute_5805(line1="10000", line3="2000", prior_year_tax="8000", short_method={})
        self.assertEqual((r["2"], r["4"], r["6"], r["10"], r["11"], r["13"]), (9000, 8000, 8000, 6000, 302, 302))
        # 2024 AGI over the limit: 5 = 110% of 8,000 = 8,800; a $1,000,000 2025 AGI uses line 2 (9,000).
        self.assertEqual(compute_5805(line1="10000", prior_year_tax="8000", prior_agi_over_limit=True, short_method={})["6"], 8800)
        self.assertEqual(compute_5805(line1="10000", prior_year_tax="8000", agi_over_million=True, short_method={})["6"], 9000)
        self.assertEqual(compute_5805(line1="10000", line3="9600", short_method={})["penalty"], 0)

    def test_regular_method(self):
        from taxora.state_ca_5805 import compute_5805
        # 6 = 9,000: installments 2,700, 3,600, 0, 2,700. Nothing paid by 4/15; 6,300 by 6/15 pays (a) on 6/15:
        # 2,700 x 61 / 365 x 8% = 36.10 -> 36.
        r = compute_5805(line1="10000", regular_method={"estimated_payments": ["0", "6300", "0", "2700"]})
        self.assertEqual((r["1a"], r["1b"], r["1c"], r["8a"], r["5b"], r["6b"], r["8b"], r["10a_1"], r["11a"], r["14"]),
                         (2700, 3600, 0, 2700, 2700, 3600, 0, 61, 36, 36))
        # (b) unpaid until the 1/15/26 payment: 15 days at 8% (11.84 -> 12) and 199 days at 7% (137.39 -> 137).
        r = compute_5805(line1="10000", regular_method={"estimated_payments": ["2700", "0", "0", "6300"]})
        self.assertEqual((r["8b"], r["7c"], r["5d"], r["6d"], r["10b_1"], r["12b_1"], r["11b"], r["13b"], r["14"]),
                         (3600, 3600, 3600, 2700, 15, 199, 12, 137, 149))
        # Paid on 8/1/25 instead: 15 days at 8% and 32 days at 7% (22.09 -> 22); 12 + 22 = 34.
        r = compute_5805(line1="10000", regular_method={"estimated_payments": ["2700", "0", "0", "2700"],
                                                        "subsequent_payments": [["2025-08-01", "3600"]]})
        self.assertEqual((r["12b_1"], r["13b"], r["14"]), (32, 22, 34))
        with self.assertRaises(ValueError):
            compute_5805(line1="10000", short_method={}, regular_method={})

    def test_form_540_line_113(self):
        from taxora.state_ca_540 import compute_540
        r = compute_540(filing_status="single", federal_agi="200000", withholding="2000",
                        ftb5805={"prior_year_tax": "30000", "short_method": {}}, reviewed=True)
        s = r["ftb_5805"]
        self.assertEqual((s["1"], s["3"], s["6"]), (r["48"] + r["61"] + r["62"], 2000, min(s["2"], 30000)))
        self.assertEqual((r["113"], s["13"]), (s["penalty"], s["penalty"]))
        self.assertGreater(r["113"], 0)
        with self.assertRaises(ValueError):
            compute_540(filing_status="single", federal_agi="200000", underpayment_penalty="5", ftb5805={}, reviewed=True)
