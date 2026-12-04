"""Form 1120 page 1 income, deductions and tax chain. Synthetic amounts only.

Printed lines: 1c = 1a - 1b; 3 = 1c - 2; 11 = 3 through 10 (4 dividends, 5 interest, 10 other);
27 = 12 through 26 (13 salaries, 17 taxes, 20 depreciation, 22 advertising, 26 other);
28 = 11 - 27; 29c = 29a + 29b; 30 = 28 - 29c; 31 = tax on line 30 (flat 21%, IRC 11(b),
to verify against Schedule J instructions before DONE); 35 owed; 36 overpayment.
"""
import unittest
from decimal import Decimal

from taxora.form1120_chain import compute


BASE = dict(
    gross_receipts="1000000.00", returns_allowances="10000.00", cost_of_goods_sold="400000.00",
    dividends="5000.00", interest="2000.00", other_income="1000.00",
    salaries="200000.00", taxes_licenses="0.00", depreciation="0.00", advertising="0.00",
    other_deductions="0.00", nol_deduction="0.00", special_deductions="0.00",
    payments="0.00",
)


class Form1120ChainTests(unittest.TestCase):
    def test_gross_profit_and_total_income(self):
        r = compute(**BASE)
        self.assertEqual(r["1c"], Decimal("990000.00"))
        self.assertEqual(r["3"], Decimal("590000.00"))
        self.assertEqual(r["11"], Decimal("598000.00"))

    def test_taxable_income_and_flat_tax(self):
        r = compute(**BASE)
        self.assertEqual(r["27"], Decimal("200000.00"))
        self.assertEqual(r["28"], Decimal("398000.00"))
        self.assertEqual(r["30"], Decimal("398000.00"))
        self.assertEqual(r["31"], Decimal("83580.00"))  # 21% of 398000.00

    def test_tax_is_quantized_to_cents_half_up(self):
        r = compute(**{**BASE, "salaries": "200000.01"})
        # taxable 397999.99 * 0.21 = 83579.9979 -> 83580.00
        self.assertEqual(r["31"], Decimal("83580.00"))

    def test_amount_owed_when_payments_short(self):
        r = compute(**{**BASE, "payments": "80000.00"})
        self.assertEqual(r["35"], Decimal("3580.00"))
        self.assertEqual(r["36"], Decimal("0.00"))

    def test_overpayment_when_payments_exceed_tax(self):
        r = compute(**{**BASE, "payments": "90000.00"})
        self.assertEqual(r["36"], Decimal("6420.00"))
        self.assertEqual(r["35"], Decimal("0.00"))

    def test_nol_and_special_deductions_reduce_taxable_income(self):
        r = compute(**{**BASE, "nol_deduction": "10000.00", "special_deductions": "2000.00"})
        self.assertEqual(r["29c"], Decimal("12000.00"))
        self.assertEqual(r["30"], Decimal("386000.00"))

    def test_loss_gives_zero_tax_not_negative(self):
        r = compute(**{**BASE, "gross_receipts": "1000.00", "returns_allowances": "0.00",
                       "salaries": "500000.00"})
        self.assertLess(r["30"], 0)
        self.assertEqual(r["31"], Decimal("0.00"))

    def test_blank_input_refused(self):
        with self.assertRaises(ValueError):
            compute(**{**BASE, "gross_receipts": None})


if __name__ == "__main__":
    unittest.main()
