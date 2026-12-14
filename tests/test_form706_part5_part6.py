"""Form 706 Part V recapitulation and Part VI Section C DSUE. Synthetic amounts only.

Source: references/federal/irs/2025/f706--2025.pdf (Rev. 8-2025), Part V items 11-24 and Part VI
Section C lines 1-10.
"""
import unittest
from decimal import Decimal

from taxora.form706_part5_part6 import dsue_portable, part5


def _zeros(**kw):
    d = {str(i): "0" for i in range(1, 25)}
    d.update(kw)
    return d


class Part5Tests(unittest.TestCase):
    def test_item11_sums_items_1_to_10_and_item13_subtracts_easement(self):
        out = part5(_zeros(**{"1": "1000", "2": "500", "10": "250", "12": "100"}))
        self.assertEqual(out["11"], Decimal("1750.00"))
        self.assertEqual(out["13"], Decimal("1650.00"))

    def test_item17_and_item24_deduction_totals(self):
        out = part5(_zeros(**{"14": "10", "15": "20", "16": "30", "18": "60", "19": "5",
                              "20": "6", "21": "7", "22": "8", "23": "9"}))
        self.assertEqual(out["17"], Decimal("60.00"))
        self.assertEqual(out["24"], Decimal("60.00") + Decimal("35.00"))

    def test_blank_item_refused(self):
        kw = _zeros()
        kw["15"] = None
        with self.assertRaises(ValueError):
            part5(kw)


class DsuePortableTests(unittest.TestCase):
    def test_portable_amount_is_smaller_of_line8_and_line9(self):
        out = dsue_portable({"1": "13990000", "2": "1000000", "4": "400000", "7": "0", "9": "13990000"})
        # line 3 = 14,990,000; line 5 = 400,000 / 0.40 = 1,000,000; line 6 = 13,990,000; line 8 = 13,990,000
        self.assertEqual(out["5"], Decimal("1000000.00"))
        self.assertEqual(out["8"], Decimal("13990000.00"))
        self.assertEqual(out["10"], Decimal("13990000.00"))

    def test_line9_limits_portable_amount(self):
        out = dsue_portable({"1": "5000000", "2": "0", "4": "0", "7": "0", "9": "3000000"})
        self.assertEqual(out["10"], Decimal("3000000.00"))

    def test_line5_zero_when_line4_zero_or_negative(self):
        out = dsue_portable({"1": "1", "2": "0", "4": "-5", "7": "0", "9": "1"})
        self.assertEqual(out["5"], Decimal("0.00"))


if __name__ == "__main__":
    unittest.main()
