"""Hand-worked checks of the Tennessee FAE 170 schedules."""
import unittest
from decimal import Decimal as D

from taxora import state_tn_fae170_schedules as s
from test_state_mo_schedules import keys as run


class TennesseeScheduleTests(unittest.TestCase):
    def test_partnership(self):
        # 200,000 + 10,000 - 5,000 - 60,000 = 145,000; + 3,000 - 8,000 = 140,000 less 50,000 = 90,000 at half = 45,000 less 5,000 loss = 40,000.
        r = run(s.compute_schedule_j, entity="partnership", line_p1=200000, line_p2=10000, line_p5=5000, line_p6=60000, line_3=3000, line_16=8000,
                line_38=5000, apportionment_ratio="0.5")
        self.assertEqual([r[k] for k in ("p11", "15", "30", "31", "32", "36", "39")], [145000, 3000, 8000, 140000, 50000, 45000, 40000])

    def test_loss_carryover(self):
        # The 60,000 self-employment deduction cannot create the loss: -70,000 + 60,000 = -10,000 at half.
        r = run(s.compute_schedule_j, entity="single member LLC", line_i1=-10000, line_i8=60000, apportionment_ratio="0.5")
        self.assertEqual([r[k] for k in ("1", "31", "32", "39", "k4", "k6")], [-70000, -70000, 0, -35000, -10000, -5000])

    def test_corporations_and_nonbusiness(self):
        r = run(s.compute_schedule_j, line_c1=40000, line_c5=1000, line_c8=500, line_m8=20000, line_m9=35000)
        self.assertEqual([r[k] for k in ("c11", "22", "31", "32", "m10", "m11", "39")], [40500, 20000, 20500, 20500, 29500, 5500, 5500])
        self.assertEqual(run(s.compute_schedule_j, entity="S corporation", line_s1=5, line_s2=4, line_s4=3)["31"], 6)

    def test_apportionment(self):
        self.assertEqual(run(s.compute_apportionment, line_16a=1, line_16b=3)["18e"], D("0.333333"))
        # Property (100 + 80) of 400 = .45, payroll .2, receipts .5 x 3: 2.15 / 5 = .43. Exempt inventory only changes franchise tax.
        r = run(s.compute_apportionment, method="property, payroll and sales (N1)", line_1a=100, line_1b=100, line_1c=320, line_1d=320, line_12a=10, line_12b=10,
                line_8a=50, line_8b=50, line_8c=50, line_8d=50, line_15a=2, line_15b=10, line_16a=5, line_16b=10)
        self.assertEqual([r[k] for k in ("13a", "13b", "13r", "18e", "14a", "14b")], [180, 400, D("0.45"), D("0.43"), 130, 350])
        self.assertEqual(run(s.compute_apportionment, method="air carrier (P)", line_n1a=1, line_n1b=4, line_16a=3, line_16b=4)["18f"], D("0.5"))

    def test_credits_and_payments(self):
        r = run(s.compute_schedules_d_e_t, line_t1=500000, line_t4=1000, line_t6=8000, line_d3=500, line_d9=200, line_e1=10, line_e2b=20, line_e6=30)
        self.assertEqual([r[k] for k in ("t3", "t5", "t7", "t10", "d5", "d10", "e7")], [5000, 6000, 4000, 7500, 4000, 4700, 60])

    def test_refusals(self):
        n1 = "property, payroll and sales (N1)"
        for function, values, words in (
            (s.compute_schedule_j, {"entity": "trust"}, "entity type"),
            (s.compute_schedule_j, {"line_p1": 5}, "only the income schedule"),
            (s.compute_schedule_j, {"apportionment_ratio": "50"}, "between 0 and 1"),
            (s.compute_schedule_j, {"line_38": 5}, "lines 36 and 37"),
            (s.compute_apportionment, {}, "everywhere so"),
            (s.compute_apportionment, {"method": "guess"}, "choose the method"),
            (s.compute_apportionment, {"line_15b": 5}, "does not use"),
            (s.compute_apportionment, {"line_16a": 5}, "cannot be more"),
            (s.compute_apportionment, {"line_8a": 5, "method": n1}, "line 7"),
            (s.compute_schedules_d_e_t, {"enhanced_machinery_credit": True}, "approval"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
