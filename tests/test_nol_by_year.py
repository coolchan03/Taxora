"""NOL by year, two buckets (checklist 10.3 draft). Source: i1120--2025.pdf line 29a rule text."""
import unittest
from taxora.nol_by_year import roll, NolByYearError


class NolByYear(unittest.TestCase):
    def test_post2017_capped_at_80_percent(self):
        # 2025: TI 100,000; post-2017 NOL 150,000 available. Limit = 80% x 100,000 = 80,000; deduction 80,000.
        r = roll([{"year": 2020, "amount": "150000.00"}], [{"year": 2025, "taxable_income": "100000.00"}])
        self.assertEqual(r["years"][0]["deduction"], "80000.00")
        self.assertEqual(r["post2017_remaining"], "70000.00")

    def test_pre2018_deducted_in_full_before_80_percent_test(self):
        # Pre-2018 NOL 30,000 (2015); post-2017 NOL 100,000 (2019). TI 100,000.
        # excess over pre-2018 = 70,000; 80% = 56,000; deduction = 30,000 + min(100,000, 56,000) = 86,000.
        r = roll([{"year": 2015, "amount": "30000.00"}, {"year": 2019, "amount": "100000.00"}],
                 [{"year": 2025, "taxable_income": "100000.00"}])
        self.assertEqual(r["years"][0]["deduction"], "86000.00")
        self.assertEqual((r["pre2018_remaining"], r["post2017_remaining"]), ("0.00", "44000.00"))

    def test_generated_loss_added_then_used_next_year(self):
        # 2024 TI = -20,000 -> generated 20,000 (post-2017). 2025 TI 50,000: limit 80% x 50,000 = 40,000;
        # available 20,000 -> deduction 20,000; carryover 0.
        r = roll([], [{"year": 2024, "taxable_income": "-20000.00"}, {"year": 2025, "taxable_income": "50000.00"}])
        self.assertEqual(r["years"][0]["carryover_out"], "20000.00")
        self.assertEqual(r["years"][1]["deduction"], "20000.00")
        self.assertEqual(r["post2017_remaining"], "0.00")

    def test_deduction_never_exceeds_taxable_income(self):
        r = roll([{"year": 2019, "amount": "500.00"}], [{"year": 2025, "taxable_income": "100.00"}])
        self.assertEqual(r["years"][0]["deduction"], "80.00")

    def test_negative_vintage_refused(self):
        with self.assertRaises(NolByYearError):
            roll([{"year": 2019, "amount": "-1.00"}], [])


if __name__ == "__main__":
    unittest.main()
