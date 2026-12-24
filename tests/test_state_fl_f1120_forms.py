"""Hand-worked checks of the Florida F-1120 schedule pages and Form F-2220."""
import unittest
from decimal import Decimal as D

from taxora import state_fl_f1120_forms as s
from test_state_mo_schedules import keys as run


class FloridaScheduleTests(unittest.TestCase):
    def test_one_and_two(self):
        r = run(s.compute_schedules_1_2, line_a1=100, line_a21=900, line_c1=50, line_c2=60, line_c4=10, line_c5=5, line_c6=9, line_b9=300)
        self.assertEqual([r[k] for k in ("a26", "b1", "b2", "b13")], [1000, 100, 0, 400])

    def test_three_and_four(self):
        # Property (90+110)/2 + 8 x 10 = 180 of 360 = .5; payroll .25; sales .4: .125 + .0625 + .2 = .3875.
        r = run(s.compute_schedules_3_4, line_f1a=90, line_f2b=110, line_f1c=200, line_f1d=200, line_r1=10, line_r2=20, line_k2a=25, line_k2b=100,
                line_h2a=30, line_h3a=10, line_h1b=80, line_h3b=20, line_n1=100000, line_u1=8750, line_u2=30000)
        self.assertEqual([r[k] for k in ("g6a", "g8a", "g8b", "k1c", "k2e", "k4e", "n3", "n4", "n9")],
                         [100, 180, 360, D("0.5"), D("0.0625"), D("0.3875"), 38750, 32750, 6000])
        r = run(s.compute_schedules_3_4, line_k2a=1, line_k2b=2, line_h2a=1, line_h1b=2, line_n1=10)
        self.assertEqual((r["k2d"], r["k3d"], r["k4e"]), (D("33.33"), D("66.67"), D("0.5")))
        r = run(s.compute_schedules_3_4, line_m2a=1, line_m2b=3, line_n1=3000)
        self.assertEqual((r["m2c"], r["n9"]), (D("0.333333"), 1000))

    def test_five_and_r(self):
        r = run(s.compute_schedules_5_r, line_v1=70, line_v24=60, line_t=100, line_q1=-5, line_q4=25)
        self.assertEqual([r[k] for k in ("v25", "q7", "q8", "q9")], [100, -5, 25, 20])

    def test_f_2220(self):
        # 90% of 10,000 = 9,000, 2,250 each. The second is 1,250 short for 73 days (a fifth of a year): 12% = 30, 10% = 25.
        r = run(s.compute_f2220, line_1=10000, line_4aa=2250, line_4ab=1000, line_4ac=2250, line_4ad=2250, line_11b=73, line_8aa=20000,
                interest_rate_percent="10")
        self.assertEqual([r[k] for k in ("2", "3a", "6b", "7b", "8cb", "9b", "12b", "13b", "14")], [9000, 2250, 1250, 3250, 10000, 1250, 30, 25, 55])
        # Last year's tax was paid, so nothing is due; an overpayment moves to the next installment.
        r = run(s.compute_f2220, line_1=10000, line_4aa=2500, line_4ab=1000, line_4ac=2000, line_4ad=2000, line_8aa=6000)
        self.assertEqual([r[k] for k in ("4cb", "5b", "6b", "14")], [250, 1250, 1000, 0])

    def test_refusals(self):
        for function, values, words in (
            (s.compute_schedules_1_2, {"line_b3": 5, "business_outside_florida": True}, "Schedule IV"),
            (s.compute_schedules_3_4, {}, "all three"),
            (s.compute_schedules_3_4, {"line_m1b": 5, "line_k2b": 5}, "not both"),
            (s.compute_schedules_3_4, {"line_m1a": 6, "line_m1b": 5}, "cannot be more"),
            (s.compute_f2220, {"interest_rate_percent": "150"}, "yearly percent"),
            (s.compute_f2220, {"line_11a": 3}, "paid in full"),
            (s.compute_f2220, {"line_1": 1000, "full_prior_year": False}, "enter the days"),
            (s.compute_f2220, {"line_1": 1000, "line_4ab": 225, "line_4ac": 225, "line_4ad": 225, "line_11a": 60, "full_prior_year": False}, "interest rate"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
