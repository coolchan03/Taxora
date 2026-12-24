"""2025 Form 1041-ES Tax Computation Worksheet Using Maximum Capital Gains Rates (f1041es--2025.pdf), hand-checked."""
import unittest
from decimal import Decimal as D

from taxora.form1041es import capital_gain_worksheet, estimated_tax


class CapitalGainWorksheet(unittest.TestCase):
    def test_qualified_dividends_and_gain(self):
        # 1 = 20,000, 2 = 12,000: 7 = 8,000, 8 = 9 = 3,250 (13-15 skipped), 11 = 8,000, 12 = 1,479; 22 = 7,900 at 15%
        # = 1,185; 26 = 4,100 at 20% = 820; 38 = 3,484; 39 = 5,386.50; 40 = 3,484.
        tax, l = capital_gain_worksheet(line1="20000", line2="12000")
        self.assertEqual((l["11"], l["12"], l["23"], l["27"], l["39"], tax),
                         (D("8000"), D("1479.00"), D("1185.00"), D("820.00"), D("5386.50"), D("3484.00")))

    def test_28_rate_gain(self):
        # Line 3 = 5,000: 6 = 7,000, 7 = 13,000, 11 = 11,450 (12 = 2,307), 22 = 4,450 (667.50), 26 = 2,550 (510),
        # 32 = 0, 36 = 1,550 at 28% = 434; 40 = 3,918.50.
        tax, l = capital_gain_worksheet(line1="20000", line2="12000", line3="5000")
        self.assertEqual((l["11"], l["32"], l["36"], l["37"], tax),
                         (D("11450"), D("0"), D("1550"), D("434.00"), D("3918.50")))

    def test_line_7_of_the_estimated_tax_worksheet(self):
        r = estimated_tax(entity="trust", entries={"1": "20100", "2": "0", "3": "0", "8": "0", "10": "0", "12": "0",
                                                   "15": "0"},
                          has_capital_gain=True, capital_gains={"2": "12000"}, reviewed=True)
        self.assertEqual((r["6"], r["7"]), (D("20000.00"), D("3484.00")))
        with self.assertRaises(Exception):
            estimated_tax(entity="trust", entries={"1": "20100", "2": "0", "3": "0", "8": "0", "10": "0", "12": "0",
                                                   "15": "0"}, has_capital_gain=True, reviewed=True)


if __name__ == "__main__":
    unittest.main()
