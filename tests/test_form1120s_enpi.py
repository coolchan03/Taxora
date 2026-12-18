"""Form 1120-S excess net passive income worksheet draft tests (synthetic amounts)."""
import unittest
from decimal import Decimal, getcontext

from taxora.form1120s_enpi import enpi_tax


class EnpiTests(unittest.TestCase):
    def test_hand_worked_example(self):
        # gross 1,000,000; passive 400,000; 25% = 250,000; excess passive 150,000;
        # ENPI = 400,000 x (150,000 / 400,000) = 150,000; taxable income large, so line 10 = 150,000; tax 31,500.
        r = enpi_tax(gross_receipts="1000000.00", passive_investment_income="400000.00",
                     directly_connected_deductions="0.00", taxable_income="1000000.00")
        self.assertEqual(r["4"], Decimal("150000.00"))
        self.assertEqual(r["10"], Decimal("150000.00"))
        self.assertEqual(r["11"], Decimal("31500.00"))

    def test_no_tax_when_passive_income_at_or_below_25_percent(self):
        r = enpi_tax(gross_receipts="1000000.00", passive_investment_income="250000.00",
                     directly_connected_deductions="0.00", taxable_income="1000000.00")
        self.assertEqual(r["11"], Decimal("0.00"))

    def test_no_tax_without_taxable_income(self):
        r = enpi_tax(gross_receipts="1000000.00", passive_investment_income="400000.00",
                     directly_connected_deductions="0.00", taxable_income="0.00")
        self.assertEqual(r["11"], Decimal("0.00"))

    def test_taxable_income_limits_the_base(self):
        r = enpi_tax(gross_receipts="1000000.00", passive_investment_income="400000.00",
                     directly_connected_deductions="0.00", taxable_income="100000.00")
        self.assertEqual(r["10"], Decimal("100000.00"))
        self.assertEqual(r["11"], Decimal("21000.00"))

    def test_directly_connected_deductions_reduce_enpi(self):
        # line 6 = 400,000 - 40,000 = 360,000; line 7 = 150,000/400,000; line 8 = 135,000; tax 28,350.
        r = enpi_tax(gross_receipts="1000000.00", passive_investment_income="400000.00",
                     directly_connected_deductions="40000.00", taxable_income="1000000.00")
        self.assertEqual(r["8"], Decimal("135000.00"))
        self.assertEqual(r["11"], Decimal("28350.00"))

    def test_blank_refused(self):
        with self.assertRaises(ValueError):
            enpi_tax(gross_receipts=None, passive_investment_income="1.00",
                     directly_connected_deductions="0.00", taxable_income="1.00")

    def test_taxable_income_cannot_be_negative(self):
        with self.assertRaisesRegex(ValueError, "taxable income"):
            enpi_tax(gross_receipts="100.00", passive_investment_income="50.00",
                     directly_connected_deductions="0.00", taxable_income="-1.00")

    def test_ratio_arithmetic_is_independent_of_process_decimal_context(self):
        original = getcontext().prec
        try:
            getcontext().prec = 6
            result = enpi_tax(gross_receipts="1000000.00", passive_investment_income="400000.00",
                              directly_connected_deductions="40000.00", taxable_income="1000000.00")
        finally:
            getcontext().prec = original
        self.assertEqual(result["8"], Decimal("135000.0000000000000000000000000000000000"))
        self.assertEqual(result["11"], Decimal("28350.00"))
