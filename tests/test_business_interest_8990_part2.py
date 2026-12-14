"""Form 8990 Part II lines 32-37. Synthetic amounts only.

Source: references/federal/irs/2025/f8990--2025.pdf (Part II lines 32-37, Excess Taxable Income and
Excess Business Interest Income).
"""
import unittest
from decimal import Decimal
from decimal import getcontext

from taxora.business_interest_8990_part2 import part2_partnership

BASE = dict(line1="0", line2="0", line3="0", line4="0", line5="1000", line22="5000", line25="0",
            line26="2000", line31="300")


class Form8990Part2Tests(unittest.TestCase):
    def test_excess_taxable_income_ratio_applied_to_line22(self):
        out = part2_partnership(**BASE)
        self.assertEqual(out["32"], Decimal("300.00"))
        self.assertEqual(out["33"], Decimal("1000.00"))
        self.assertEqual(out["34"], Decimal("1000.00"))
        self.assertEqual(out["35"], Decimal("0.5"))
        self.assertEqual(out["36"], Decimal("2500.00"))

    def test_zero_line26_gives_zero_ratio(self):
        out = part2_partnership(**dict(BASE, line26="0"))
        self.assertEqual(out["35"], Decimal("0"))
        self.assertEqual(out["36"], Decimal("0.00"))

    def test_excess_business_interest_income_floor_at_zero(self):
        out = part2_partnership(**dict(BASE, line25="500", line1="200", line2="100", line3="100"))
        self.assertEqual(out["37"], Decimal("100.00"))
        out2 = part2_partnership(**dict(BASE, line25="100", line1="200"))
        self.assertEqual(out2["37"], Decimal("0.00"))

    def test_negative_line31_rejected(self):
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            part2_partnership(**dict(BASE, line31="-5"))

    def test_ratio_keeps_full_precision_before_line36_rounding(self):
        out = part2_partnership(**dict(BASE, line22="10000", line5="3", line4="1", line26="3", line25="0"))
        self.assertEqual(out["34"], Decimal("1.00"))
        self.assertEqual(out["35"], Decimal("0.33333333333333333333333333333333333333"))
        self.assertEqual(out["36"], Decimal("3333.33"))

    def test_ratio_is_independent_of_global_decimal_precision(self):
        original = getcontext().prec
        try:
            getcontext().prec = 6
            out = part2_partnership(**dict(BASE, line22="10000", line5="3", line4="1", line26="3", line25="0"))
        finally:
            getcontext().prec = original
        self.assertEqual(out["36"], Decimal("3333.33"))


if __name__ == "__main__":
    unittest.main()
