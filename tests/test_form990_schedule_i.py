"""Schedule I (taxora/form990_schedule_i.py)."""
import unittest
from decimal import Decimal as D

from taxora.form990_schedule_i import part2, part3


def r(kind, cash, noncash="0"):
    return {"kind": kind, "cash": cash, "noncash": noncash}


class ITests(unittest.TestCase):
    def test_part2(self):
        res = part2(recipients=[r("exempt_or_government", "20000"), r("exempt_or_government", "4000", "2000"),
                                r("other", "7500.50")], form990_part9_line1_a="40000", reviewed=True)
        self.assertEqual((res["line2"], res["line3"], res["total_cash"], res["total_noncash"]),
                         (2, 1, D("31500.50"), D("2000.00")))

    def test_part3(self):
        res = part3(rows=[{"cash": "1000", "noncash": "250"}, {"cash": "500", "noncash": "0"}],
                    form990_part9_line2_a="1750", reviewed=True)
        self.assertEqual((res["total_cash"], res["total_noncash"]), (D("1500.00"), D("250.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "more than \\$5,000"):
            part2(recipients=[r("other", "5000")], form990_part9_line1_a="9000", reviewed=True)
        with self.assertRaisesRegex(ValueError, "Part IX line 1"):
            part2(recipients=[r("other", "6000")], form990_part9_line1_a="5999.99", reviewed=True)
        with self.assertRaises(ValueError):
            part2(recipients=[r("church", "9000")], form990_part9_line1_a="9000", reviewed=True)
        with self.assertRaises(ValueError):
            part2(recipients=[r("other", "-1")], form990_part9_line1_a="9000", reviewed=True)
        with self.assertRaisesRegex(ValueError, "Part IX line 2"):
            part3(rows=[{"cash": "100", "noncash": "0"}], form990_part9_line2_a="99", reviewed=True)
        with self.assertRaises(ValueError):
            part3(rows=[], form990_part9_line2_a="0", reviewed=False)


if __name__ == "__main__":
    unittest.main()
