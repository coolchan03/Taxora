"""Hand-worked checks of the Pennsylvania business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_pa_business as pa
from test_state_mo_schedules import keys as run


class PennsylvaniaBusinessTests(unittest.TestCase):
    def test_rct103_oldest_first(self):
        # 40% of 100,000 = 40,000: 30,000 from the oldest year and 10,000 of the next 25,000.
        r = run(pa.compute_rct103, line_1=100000, line_d1=30000, line_d2=25000)
        self.assertEqual([r[k] for k in ("2", "3", "4", "e1", "e2", "f1", "f2")], [55000, 40000, 40000, 30000, 10000, 0, 15000])
        self.assertEqual(run(pa.compute_rct103, line_1=-700)["f21"], 700)

    def test_rct101_apportioned(self):
        # 200,000 - 10,000 + 20,000 = 210,000; less 10,000 nonbusiness = 200,000 x .25 = 50,000 + 4,000 = 54,000.
        # Loss 21,600 leaves 32,400 x 7.99% = 2,588.76 -> 2,589; paid 3,000 -> 411 over, 11 moved, 400 back.
        r = run(pa.compute_rct101, line_s1a=250000, line_s1b=1000000, line_1=200000, line_2a=10000, line_3a=20000, line_5=10000, line_9=4000,
                line_11=21600, line_p3=3000, line_p6=11)
        self.assertEqual([r[k] for k in ("s1c", "4", "6", "8", "10", "12", "14", "p5", "p7")],
                         [D(".25"), 210000, 200000, 50000, 54000, 32400, 2589, -411, 400])

    def test_rct101_all_in_state_and_innovation_deduction(self):
        r = run(pa.compute_rct101, line_1=10000, line_13=5000, all_business_in_pennsylvania=True)
        self.assertEqual((r["10"], r["14"], r["p5"]), (10000, 400, 400))        # 5,000 x 7.99% = 399.50
        self.assertEqual(run(pa.compute_rct101, line_1=-10, all_business_in_pennsylvania=True)["14"], 0)

    def test_schedule_h(self):
        # property .5, no payroll, sales .25: average .375 of 80,000.
        r = run(pa.compute_schedule_h, line_p1a=200, line_p1b=100, line_s1a=400, line_s1b=100, line_6=80000)
        self.assertEqual([r[k] for k in ("1", "2", "3", "4", "5", "7")], [D(".5"), 0, D(".25"), D(".75"), D(".375"), 30000])
        self.assertEqual(run(pa.compute_schedule_h, line_8a=1, line_8b=3, line_6=300)["7"], 100)

    def test_pa20s(self):
        r = run(pa.compute_pa20s_pa65, line_1a=80000, line_2e=30000, line_3=500, line_5b=1500, line_10=90000, line_a1=1000, line_a7=20000,
                line_14a=100, line_14b=50, s_corporation=True)
        self.assertEqual([r[k] for k in ("1e", "2d", "2h", "9", "11", "12", "14c", "a6", "a8")], [80000, 50000, 30000, 2000, 82000, 8000, 150, 83000, 63000])
        r = run(pa.compute_pa20s_pa65, line_1a=80000, line_2e=30000, line_5b=1500, only_nonresident_owners=True)
        self.assertEqual(r["11"], 31500)

    def test_owner_schedules(self):
        r = run(pa.compute_rk1, line_1=80000, line_4=-1000, line_12=700, profit_or_stock_percent="25", loss_percent="50")
        self.assertEqual((r["1"], r["4"], r["12"]), (20000, -500, 700))
        # Loss of 5,000 is absorbed by 8,000 of services; the 1,000 gain stands: 4,000 x 3.07% = 122.80.
        r = run(pa.compute_nrk1, line_1=-10000, line_2=2000, line_10=8000, profit_or_stock_percent="50", loss_percent="50")
        self.assertEqual((r["1"], r["6x"], r["6"]), (-5000, 4000, 123))
        self.assertEqual(run(pa.compute_nrk1, line_1=100, individual_estate_or_trust=False)["6"], 0)
        r = run(pa.compute_nw, line_x=100000, line_b1=1000, line_b2=500, line_c=70)
        self.assertEqual((r["a"], r["b"], r["d"]), (3070, 1500, 1500))
        self.assertEqual(run(pa.compute_nw, line_x=100, line_b1=10)["o"], 7)

    def test_refusals(self):
        for function, values, words in (
            (pa.compute_rct101, {"line_1": 5}, "needs total sales"),
            (pa.compute_rct101, {"line_s1b": 5, "line_s2b": 5}, "not both"),
            (pa.compute_rct101, {"line_5": 5, "all_business_in_pennsylvania": True}, "stay blank"),
            (pa.compute_rct101, {"line_1": 100, "line_11": 41, "all_business_in_pennsylvania": True}, "40 percent"),
            (pa.compute_rct101, {"line_1": 100, "line_13": 51, "all_business_in_pennsylvania": True}, "more than half"),
            (pa.compute_rct101, {"line_p4": 1, "all_business_in_pennsylvania": True}, "Section C line 16"),
            (pa.compute_rct101, {"line_p6": 1, "all_business_in_pennsylvania": True}, "overpayment"),
            (pa.compute_schedule_h, {"line_p1b": 5}, "cannot be more"),
            (pa.compute_schedule_h, {"line_p1a": 5, "line_8b": 5}, "not both"),
            (pa.compute_schedule_h, {}, "at least one"),
            (pa.compute_pa20s_pa65, {"line_15": 5, "s_corporation": True}, "partnerships only"),
            (pa.compute_pa20s_pa65, {"line_19": 5}, "S corporations only"),
            (pa.compute_pa20s_pa65, {"line_3": 5, "only_nonresident_owners": True}, "must be zero"),
            (pa.compute_pa20s_pa65, {"line_2g": 5, "s_corporation": True}, "more than line 1d"),
            (pa.compute_pa20s_pa65, {"line_e7": 5, "s_corporation": True}, "cannot be negative"),
            (pa.compute_rk1, {"loss_percent": "101"}, "between 0 and 100"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
