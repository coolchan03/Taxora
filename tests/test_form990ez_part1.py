"""Form 990-EZ Part I arithmetic. Synthetic amounts only.

Source: references/federal/irs/2025/f990ez--2025.pdf, Part I lines 5c, 6d, 7c, 9, 17, 18, 21.
"""
import unittest
from decimal import Decimal

from taxora.form990ez_part1 import part1, part2_balance, tie_part2_to_part1


def _base(**kw):
    d = {k: "0" for k in ("1", "2", "3", "4", "5a", "5b", "6a", "6b", "6c", "7a", "7b", "8",
                          "10", "11", "12", "13", "14", "15", "16", "19", "20")}
    d.update(kw)
    return d


class Form990EzPart1Tests(unittest.TestCase):
    def test_revenue_and_expense_totals_and_net_assets(self):
        out = part1(_base(**{"1": "10000", "4": "500", "5a": "3000", "5b": "1000",
                             "6a": "2000", "6b": "0", "6c": "500", "7a": "900", "7b": "400",
                             "10": "4000", "12": "2000", "19": "1000", "20": "-100"}))
        self.assertEqual(out["5c"], Decimal("2000.00"))
        self.assertEqual(out["6d"], Decimal("1500.00"))
        self.assertEqual(out["7c"], Decimal("500.00"))
        self.assertEqual(out["9"], Decimal("14500.00"))
        self.assertEqual(out["17"], Decimal("6000.00"))
        self.assertEqual(out["18"], Decimal("8500.00"))
        self.assertEqual(out["21"], Decimal("9400.00"))

    def test_blank_line_refused(self):
        kw = _base()
        kw["12"] = None
        with self.assertRaises(ValueError):
            part1(kw)


class Form990EzPart2Tests(unittest.TestCase):
    def test_total_assets_and_net_assets(self):
        out = part2_balance({"22": "5000", "23": "10000", "24": "250", "26": "1000"})
        self.assertEqual(out["25"], Decimal("15250.00"))
        self.assertEqual(out["27"], Decimal("14250.00"))

    def test_tie_to_part1_line21(self):
        self.assertEqual(tie_part2_to_part1("9400", "9400"), [])
        self.assertEqual(len(tie_part2_to_part1("9400", "9000")), 1)


if __name__ == "__main__":
    unittest.main()
