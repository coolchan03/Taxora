"""Form 7203 Part I stock basis roll-forward. Synthetic amounts only.

Source: references/federal/irs/2025/f7203--2025.pdf (Rev. December 2022), Part I lines 1-15 and the
line 6 note about the excess distribution reported as capital gain.
"""
import unittest
from decimal import Decimal

from taxora.form7203_stock_basis import stock_basis

BASE = {"1": "1000.00", "2": "100.00", "3a": "300.00", "3b": "0.00", "3c": "0.00", "3d": "10.00",
        "3e": "0.00", "3f": "0.00", "3g": "0.00", "3h": "0.00", "3i": "0.00", "3j": "0.00",
        "3k": "5.00", "3l": "0.00", "3m": "0.00", "6": "200.00", "8a": "20.00", "8b": "0.00",
        "8c": "0.00", "11": "150.00", "12": "0.00", "13": "0.00"}


class StockBasisTests(unittest.TestCase):
    def test_basis_roll_forward_lines_4_to_15(self):
        out = stock_basis(BASE)
        self.assertEqual(out["4"], Decimal("315.00"))
        self.assertEqual(out["5"], Decimal("1415.00"))
        self.assertEqual(out["7"], Decimal("1215.00"))
        self.assertEqual(out["9"], Decimal("20.00"))
        self.assertEqual(out["10"], Decimal("1195.00"))
        self.assertEqual(out["15"], Decimal("1045.00"))
        self.assertEqual(out["gain_on_distribution"], Decimal("0.00"))

    def test_distribution_over_basis_is_gain_and_basis_is_zero(self):
        kw = dict(BASE, **{"1": "0.00", "2": "0.00", "3a": "0.00", "3d": "0.00", "3k": "0.00",
                           "6": "50.00", "8a": "0.00", "11": "0.00"})
        out = stock_basis(kw)
        self.assertEqual(out["7"], Decimal("0.00"))  # zero or less enters -0- per line 7
        self.assertEqual(out["15"], Decimal("0.00"))
        self.assertEqual(out["gain_on_distribution"], Decimal("50.00"))

    def test_blank_required_line_refused(self):
        kw = dict(BASE, **{"11": None})
        with self.assertRaises(ValueError):
            stock_basis(kw)


if __name__ == "__main__":
    unittest.main()
