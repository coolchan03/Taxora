"""Hand-checked tests for Kansas 2025 Schedule K-210 (taxora/state_ks_k210.py) and its link to K-40 line 31.

Schedule with instructions: k-21025.pdf, pinned in data/ks-2025-sources-sha256.json. 9% to December 31, 2025, 8% after.
"""
import unittest
from decimal import Decimal as D

from taxora import release_scope
from taxora.state_ks_k210 import compute_k210
from taxora.state_ks_k40 import compute_k40


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class ScheduleK210(unittest.TestCase):
    def test_timely_payer_matches_the_standalone_sheet(self):
        # 2 = 3,600; 3 = 3,000; 9 = 750 a quarter cumulative; withholding 250 a quarter leaves 500, 1,000, 1,500, 2,000.
        # 500 x 61 x 9%/365 = 7.52 -> 8; 1,000 x 92 = 22.68 -> 23; 1,500 x 107 = 39.58 -> 40 and 15 days at 8% = 4.93 -> 5;
        # 2,000 x 90 at 8% = 39.45 -> 39. Total 115.
        r = compute_k210(line1="4000", prior_year_tax="3000", withholding="1000")
        self.assertEqual([r["11" + c] for c in "abcd"], [500, 1000, 1500, 2000])
        self.assertEqual(([r["13" + c] for c in "abc"], r["14c"], r["14d"]), ([61, 92, 107], 15, 90))
        self.assertEqual([r["17" + c] for c in "abcd"], [8, 23, 45, 39])
        self.assertEqual(r["18"], 115)
        from taxora.entry_states import compute
        old = compute("KS Schedule K-210", {"line_1_tax_form_k40_line_18": "4000", "line_3_tax_of_2024_form_k40_line_19": "3000",
                                            "line_4_kansas_tax_withheld": "1000", "reviewed": "1"})
        self.assertEqual(old["18"], r["18"])

    def test_late_payment(self):
        # The instructions' example: the June installment paid June 28 counts 13 days. 9 = 2,250 a quarter; only the
        # June payment is late: 2,250 x 13 x 9%/365 = 7.21 -> 7.
        r = compute_k210(line1="10000", prior_year_tax="9000", estimated_payments=["2250", "0", "2250", "2250"],
                         later_payments=[["2025-06-28", "2250"]])
        self.assertEqual((r["11b"], r["13b"], r["17b"], r["18"]), (2250, 13, 7, 7))

    def test_exceptions(self):
        self.assertIn("exception", compute_k210(line1="1400", withholding="1000"))
        self.assertIn("exception", compute_k210(line1="9000", farmer=True, farmer_paid_by_march_1=True))
        # No 2024 return: line 3 is 0, so exception 1 needs nothing.
        self.assertEqual(compute_k210(line1="10000")["18"], 0)
        # Annualized tax of 100 a period: 22.5, 45, 67.5, 90 -> 23, 45, 68, 90, met by 750 a quarter of withholding.
        r = compute_k210(line1="4000", prior_year_tax="3000", withholding="3000", annualized_tax=["100"] * 4)
        self.assertEqual(([r["10a" + c] for c in "abcd"], r["18"]), ([23, 45, 68, 90], 0))
        # Filed and paid by January 31: nothing more is required for the January column.
        r = compute_k210(line1="4000", prior_year_tax="3000", withholding="1000", paid_by_january_31=True)
        self.assertEqual((r["11d"], r["16d"]), (1250, 25))  # 2,250 required less 1,000 withheld: 1,250 x 90 x 8%/365 = 24.66

    def test_k40_line_31(self):
        base = dict(filing_status="single", federal_agi="150000", reviewed=True)
        plain = compute_k40(**base)
        r = compute_k40(**base, k210={"prior_year_tax": "20000"})
        self.assertEqual((r["k210"]["1"], r["31"]), (plain["18"], r["k210"]["18"]))
        self.assertGreater(r["31"], 0)
        self.assertEqual(r["32"], plain["32"] + r["31"])
        with self.assertRaises(ValueError):
            compute_k40(**base, estimated_tax_penalty="5", k210={})

    def test_screen_boxes(self):
        from taxora import entry_states
        r = entry_states.compute("KS K-40", {"filing_status": "single", "federal_agi": "150000", "reviewed": "1",
                                             "k210.prior_year_tax": "20000", "k210.estimated_payments.a": "1000"})
        self.assertEqual((r["k210"]["6a"], r["31"]), (1000, r["k210"]["18"]))


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class StandaloneSheetUsesTheSameSchedule(unittest.TestCase):
    def test_days_from_january_15_and_farmer_line_10b(self):
        from taxora.state_ks_homestead import compute_k210 as sheet
        # The balance paid 30 days after January 15: 2,000 x 30 x 8%/365 = 13.15 -> 13; the September column keeps its 15 days.
        r = sheet(line_1_tax_form_k40_line_18="4000", line_3_tax_of_2024_form_k40_line_19="3000",
                  line_4_kansas_tax_withheld="1000", days_from_january_15="30", reviewed=True)
        self.assertEqual((r["16c"], r["16d"], r["18"]), (5, 13, 89))
        # A farmer or fisher with annualized income: 10b = 66.66% of the last column's tax, now figured.
        r = sheet(line_1_tax_form_k40_line_18="9000", line_3_tax_of_2024_form_k40_line_19="9000",
                  line_4_kansas_tax_withheld="1000", farmer_or_fisher=True, uses_annualized_income=True,
                  line_t4_tax_on_annualized_income_column_4="3000", reviewed=True)
        self.assertEqual(r["10d"], 2000)
