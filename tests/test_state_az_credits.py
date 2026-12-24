"""Hand-worked checks of Arizona Forms 301 and 309."""
import unittest
from decimal import Decimal as D

from taxora import state_az_credits as az
from test_state_mo_schedules import keys as run


class CreditTests(unittest.TestCase):
    def test_309_instruction_example(self):
        # The instructions' Mr. and Mrs. R: .5402 x 2,086 = 1,127; .6824 x 2,154 = 1,470; credit 1,127.
        r = run(az.compute_309, line_2a=47000, line_3a=47000, line_4a=47000, line_7=2086, line_9=87000, line_12=2154, line_14=68875)
        self.assertEqual([r[k] for k in ("6", "10", "11", "15", "16", "17")], [47000, D(".5402"), 1127, D(".6824"), 1470, 1127])

    def test_301_order_and_carryforward(self):
        r = run(az.compute_301, line_26=1000, line_27=100, line_32=200, line_2a=300, line_6a=400, line_6b=50, line_7a=400, line_14a=50, line_59=20)
        # 1,100 - 200 = 900; less 20 leaves 880: 300 and 50 first, then 450, then 80 of 400.
        self.assertEqual([r[k] for k in ("33", "35", "47", "39", "40", "7d", "58", "60")], [900, 300, 50, 450, 80, 320, 880, 900])

    def test_allocation(self):
        r = run(az.compute_309_allocation, line_c1=47000, line_c2=4375, line_c6=17500, line_c8=875)
        self.assertEqual((r["c11"], r["c13"]), (68875, 68000))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 59"):
            run(az.compute_301, line_26=10, line_59=11)
        with self.assertRaisesRegex(ValueError, "line 9"):
            run(az.compute_309, line_3a=5, line_4a=5)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            run(az.compute_301, line_26=-1)


if __name__ == "__main__":
    unittest.main()
