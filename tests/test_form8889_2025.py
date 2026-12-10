"""Form 8889 (2025) rough draft: HSA limits printed on f8889--2025.pdf line 3 ($4,300 self-only, $8,550 family)."""
import unittest

from taxora.form8889_2025 import Form8889Error, hsa as h


class Form8889Draft(unittest.TestCase):
    def test_self_only_deduction_within_limit(self):
        r = h(coverage="self-only", line2_contributions="3000.00")
        self.assertEqual((r["5"], r["8"], r["12"], r["13"]), ("4300.00", "4300.00", "4300.00", "3000.00"))

    def test_family_limit_with_employer_contribution(self):
        # limit 8,550; employer 2,000 -> line 11 2,000; line 12 = 6,550; deduction min(contrib 8,000, 6,550) = 6,550
        r = h(coverage="family", line2_contributions="8000.00", line9_employer="2000.00")
        self.assertEqual((r["12"], r["13"]), ("6550.00", "6550.00"))

    def test_excess_distribution_10_percent(self):
        # distributions 1,000 with 300 qualified medical -> line 16 700 (taxable)
        # last-month rule 500 + funding 0 -> line 20 500 -> line 21 50.00
        r = h(line14a_total_dist="1000.00", line15_qualified_medical="300.00", line18_last_month="500.00")
        self.assertEqual((r["16"], r["20"], r["21"]), ("700.00", "500.00", "50.00"))

    def test_refusals(self):
        with self.assertRaises(Form8889Error):
            h(coverage="other")
        with self.assertRaises(Form8889Error):
            h(line2_contributions="-1")


if __name__ == "__main__":
    unittest.main()
