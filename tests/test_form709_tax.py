"""Form 709 Part 2 tax computation, lines 1-19. Synthetic amounts only.

Sources: references/federal/irs/2025/f709--2025.pdf (Tax Computation captions, lines 1-19);
i709--2025.pdf (Table for Computing Gift Tax; basic exclusion 13,990,000; basic credit 5,541,800).
"""
import unittest
from decimal import Decimal

from taxora.form709_tax import gift_tax, tentative_tax


class GiftTaxTests(unittest.TestCase):
    def test_table_bands(self):
        self.assertEqual(tentative_tax(Decimal("10000")), Decimal("1800.00"))
        self.assertEqual(tentative_tax(Decimal("20000")), Decimal("3800.00"))
        self.assertEqual(tentative_tax(Decimal("1000000")), Decimal("345800.00"))
        self.assertEqual(tentative_tax(Decimal("1500000")), Decimal("545800"))

    def test_small_current_gifts_sheltered_by_credit(self):
        out = gift_tax(sched_a_line11_current_taxable="5000000")
        self.assertEqual(out["3"], Decimal("5000000"))
        self.assertEqual(out["12"], out["6"])
        self.assertEqual(out["19"], Decimal("0.00"))

    def test_line5_removes_prior_period_tax_on_prior_taxable_gifts(self):
        out = gift_tax(sched_a_line11_current_taxable="1000000", sched_b_line3_prior_taxable="1000000")
        self.assertEqual(out["4"], tentative_tax(Decimal("2000000")))
        self.assertEqual(out["5"], tentative_tax(Decimal("1000000")))
        self.assertEqual(out["6"], out["4"] - out["5"])

    def test_credit_reduced_by_prior_credits_and_capped_at_line6(self):
        out = gift_tax(sched_a_line11_current_taxable="13000000", line8_prior_credits="1000000")
        self.assertEqual(out["9"], Decimal("5541800") - Decimal("1000000"))
        self.assertEqual(out["12"], out["9"])
        self.assertEqual(out["19"], out["15"])

    def test_gst_and_prepaid_flow_to_line19(self):
        out = gift_tax(sched_a_line11_current_taxable="20000000", line16_gst_tax="100",
                       line18_prepaid="50000")
        self.assertEqual(out["17"], out["15"] + Decimal("100"))
        self.assertEqual(out["19"], out["17"] - Decimal("50000"))

    def test_negative_input_refused(self):
        with self.assertRaises(ValueError):
            gift_tax(sched_a_line11_current_taxable="-1")


if __name__ == "__main__":
    unittest.main()
