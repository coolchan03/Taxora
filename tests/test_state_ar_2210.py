"""Hand-checked tests for Arkansas 2025 Form AR2210 (taxora/state_ar_2210.py).

Sources (data/ar-2025-sources-sha256.json): 2025_AR2210_Penalty_for_Underpayment_of_EstimatedTax_1.pdf and
2025_AR2210_Instructions.pdf (the penalty computation example).
"""
import unittest

from taxora import release_scope


@unittest.skipUnless(release_scope.states_active(), "state packages off")
class AR2210Tests(unittest.TestCase):
    def test_instructions_example_total(self):
        from taxora.state_ar_2210 import compute_ar2210
        # The instructions' example: tax 5,000, payments 2,000, 2024 tax 3,000 -> 6 = 3,000; 750 due and 500 paid a quarter.
        # A: 250 for 61 days = 4.18 -> 4. B: 11 = 250, 13 = 500 for 92 days = 12.60 -> 13. C: 11 = 0, 13 = 750 to
        # 1-15-2026 (122 days) = 25.07 -> 25. D: 12 = 250 carried, 13 = 1,000 for 90 days = 24.66 -> 25. Total 67, the
        # example's total.
        r = compute_ar2210(line1="5000", line3="2000", prior_year_tax="3000")
        self.assertEqual((r["2"], r["4"], r["6"], r["7A"], r["8A"], r["13A"], r["16A"]), (4500, 3000, 3000, 750, 500, 250, 4))
        self.assertEqual((r["11B"], r["13B"], r["16B"], r["11C"], r["13C"], r["16C"]), (250, 500, 13, 0, 750, 25))
        self.assertEqual((r["12D"], r["13D"], r["15D_1"], r["16D"], r["17"]), (250, 1000, 90, 25, 67))

    def test_parts_paid_and_estimates(self):
        from taxora.state_ar_2210 import compute_ar2210
        # Column D paid in two parts: 500 after 30 days (4.11 -> 4) and the rest on 4-15-2026 (12.33 -> 12).
        r = compute_ar2210(line1="5000", line3="2000", prior_year_tax="3000", paid={"D": [["2026-02-14", "500"]]})
        self.assertEqual((r["16D_1"], r["16D_2"], r["16D"], r["17"]), (4, 12, 16, 58))
        # 250 of estimated tax in each period covers each installment: no penalty.
        r = compute_ar2210(line1="5000", line3="2000", prior_year_tax="3000", estimated_payments=["250"] * 4)
        self.assertEqual((r["13A"], r["14A"], r["17"]), (0, 0, 0))
        self.assertEqual(compute_ar2210(line1="5000", line3="4000")["penalty"], 0)
        with self.assertRaises(ValueError):
            compute_ar2210(line1="5000", line3="2000", paid={"A": [["2025-01-01"]]})

    def test_returns_take_the_penalty(self):
        from taxora.state_ar_1002 import compute_ar1002
        # Trust: interest 150,000 -> 21 = 147,530; 22 = 3,809 + 3.9% x 47,530 = 5,662.67 -> 5,663; 26 = 5,634. 2024 tax
        # 4,000 -> 6 = 4,000; 1,000 due a quarter and nothing paid, so each column carries the ones before:
        # A 1,000 x 61 days = 16.71 -> 17; B 2,000 x 92 days = 50.41 -> 50; C 3,000 x 122 days = 100.27 -> 100;
        # D 4,000 x 90 days = 98.63 -> 99; 38B = 266.
        r = compute_ar1002(lines={"1": "150000"}, ar2210={"prior_year_tax": "4000"}, reviewed=True)
        s = r["ar2210"]
        self.assertEqual((r["26B"], s["13B"], s["13D"], s["16A"], s["16B"], s["16C"], s["16D"], r["38B"]),
                         (5634, 2000, 4000, 17, 50, 100, 99, 266))
        self.assertEqual(r["38C"], r["37"] + 266)
        with self.assertRaises(ValueError):
            compute_ar1002(lines={"1": "150000"}, penalty="5", ar2210={}, reviewed=True)

    def test_ar1000f_line_52b(self):
        from decimal import Decimal as D
        from taxora.state_ar_return import compute_ar1000f
        # Single, wages 120,000, 1,000 withheld, 2024 net tax 2,000: 4 = line 38 - 1,000 > 1,000, 6 = 2,000.
        r = compute_ar1000f(filing_status=1, income={"8": {"a": "120000"}}, payments={"39a": {"amount": "1000"}},
                            ar2210={"prior_year_tax": "2000"}, reviewed=True)
        s = r["ar2210"]
        self.assertEqual((s["1"], s["3"], s["6"], s["7A"], s["8A"], s["13A"]), (r["38"], 1000, 2000, 500, 250, 250))
        self.assertEqual((r["52b"], r["52c"]), (s["17"], r["51"] + s["17"]))
        with self.assertRaises(ValueError):
            compute_ar1000f(filing_status=1, income={"8": {"a": "120000"}}, penalty_exception=3, ar2210={}, reviewed=True)
