"""Form 1120-S Schedule D Part III built-in gains tax draft tests (synthetic amounts)."""
import unittest
from decimal import Decimal

from taxora.form1120s_builtin_gains import built_in_gains_tax


class BuiltInGainsTests(unittest.TestCase):
    def test_smallest_of_three_drives_line18(self):
        r = built_in_gains_tax(line16="100000.00", line17="80000.00", schedule_b_line8="90000.00")
        self.assertEqual(r["18"], Decimal("80000.00"))
        self.assertEqual(r["23"], Decimal("16800.00"))

    def test_deduction_and_credit_carryforward_reduce_tax(self):
        r = built_in_gains_tax(line16="100000.00", line17="100000.00", schedule_b_line8="100000.00",
                               line19="20000.00", line22="5000.00")
        self.assertEqual(r["20"], Decimal("80000.00"))
        self.assertEqual(r["23"], Decimal("11800.00"))

    def test_zero_when_deduction_exceeds_base(self):
        r = built_in_gains_tax(line16="10.00", line17="10.00", schedule_b_line8="10.00", line19="50.00")
        self.assertEqual(r["23"], Decimal("0.00"))

    def test_blank_refused(self):
        with self.assertRaises(ValueError):
            built_in_gains_tax(line16=None, line17="1.00", schedule_b_line8="1.00")

    def test_rounds_tax_half_up_to_cents(self):
        r = built_in_gains_tax(line16="1.00", line17="1.00", schedule_b_line8="1.00")
        self.assertEqual(r["21"], Decimal("0.21"))

    def test_rejects_negative_taxable_income_and_credits(self):
        with self.assertRaises(ValueError):
            built_in_gains_tax(line16="1.00", line17="-1.00", schedule_b_line8="1.00")
        with self.assertRaises(ValueError):
            built_in_gains_tax(line16="1.00", line17="1.00", schedule_b_line8="1.00", line22="-1.00")
