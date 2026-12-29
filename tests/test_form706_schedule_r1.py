"""Schedule R-1 (Form 706) Part II GST tax on a direct skip from a trust.

Sources: f706sr1--2025.pdf; i706--2025.pdf page 52. Synthetic values, hand-checked.
"""
import unittest
from decimal import Decimal as D

from taxora.form706_schedule_r1 import schedule_r1


def run(**kw):
    args = {"items": ["1000000.00"], "line3": "0", "line5": "0", "line7": "0", "reviewed": True}
    args.update(kw)
    return schedule_r1(**args)


class ScheduleR1Tests(unittest.TestCase):
    def test_hand_case(self):
        # 2 = 1,000,000 + 500,000; 3 = 250,000; 4 = 1,750,000; 5 = 50,000;
        # 6 = 1,700,000; 7 = 700,000; 8 = 1,000,000; 9 = 1,000,000 / 3.5 = 285,714.29.
        r = run(items=["1000000.00", "500000.00"], line3="250000.00", line5="50000.00",
                line7="700000.00")
        self.assertEqual((r["2"], r["3"], r["4"], r["5"], r["6"], r["7"], r["8"], r["9"]),
                         (D("1500000.00"), D("250000.00"), D("1750000.00"), D("50000.00"),
                          D("1700000.00"), D("700000.00"), D("1000000.00"), D("285714.29")))
        self.assertTrue(r["property_bears_tax"])

    def test_tax_exclusive_uses_40_percent(self):
        # i706 page 52: if the line 2 property will not bear the GST tax, use 40% instead.
        r = run(items=["1000000.00"], property_bears_tax=False)
        self.assertEqual(r["9"], D("400000.00"))
        self.assertFalse(r["property_bears_tax"])

    def test_item_entries_accept_value_mappings(self):
        r = run(items=[{"description": "Trust A", "value": "500.00"}, {"value": "250.00"}])
        self.assertEqual(r["2"], D("750.00"))
        self.assertEqual(r["9"], D("214.29"))   # 750 / 3.5 = 214.2857

    def test_rounding_half_up_to_cents(self):
        # 100 / 3.5 = 28.571428... -> 28.57; 101 / 3.5 = 28.857142... -> 28.86.
        self.assertEqual(run(items=["100.00"])["9"], D("28.57"))
        self.assertEqual(run(items=["101.00"])["9"], D("28.86"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 5 can't be more than line 4"):
            run(items=["100.00"], line5="100.01")
        with self.assertRaisesRegex(ValueError, "line 7 can't be more than line 6"):
            run(items=["100.00"], line7="100.01")
        with self.assertRaisesRegex(ValueError, "can't be negative"):
            run(items=["-1.00"])
        with self.assertRaises(ValueError):
            run(items=[])
        with self.assertRaises(ValueError):
            run(items=["not an amount"])
        with self.assertRaises(ValueError):
            run(items=[{"description": "missing value"}])
        with self.assertRaises(ValueError):
            run(line7=None)
        with self.assertRaises(ValueError):
            run(reviewed=False)
        with self.assertRaises(ValueError):
            run(property_bears_tax="yes")


if __name__ == "__main__":
    unittest.main()
