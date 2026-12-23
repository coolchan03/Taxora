"""Hand-worked checks of the Ohio pass-through returns and city net profit returns."""
import unittest
from decimal import Decimal as D

from taxora import state_oh_business as s
from taxora import state_oh_local_business as c
from test_state_mo_schedules import keys as run


class OhioBusinessTests(unittest.TestCase):
    def test_it_4738(self):
        # 100,000 + 12,000 - 2,000 = 110,000. Property (20+80)/200 = .5 x .2, payroll .25 x .2, sales .5 x .6: .1 + .05 + .3 = .45; 49,500 x 3% = 1,485.
        r = run(s.compute_it4738, line_22=100000, line_33b=12000, line_39=2000, line_43aw=20, line_43bw=10, line_43ae=120, line_43be=10, line_44w=25,
                line_44e=100, line_45w=50, line_45e=100, line_11=1000, line_14=100, line_20=5)
        self.assertEqual([r[k] for k in ("36", "42", "3", "43cw", "43ce", "43cr", "43cx", "44x", "45x", "46", "5", "9", "15", "19", "21")],
                         [112000, 2000, 110000, 100, 200, D("0.5"), D("0.1"), D("0.05"), D("0.3"), D("0.45"), 49500, 1485, 1100, 385, 390])

    def test_ratio_without_a_factor(self):
        # The instructions' example: no payroll means property 25 percent and sales 75 percent.
        r = run(s.compute_it4738, line_22=1000, line_43aw=1, line_43ae=2, line_45w=1, line_45e=1, line_11=100, line_17=20)
        self.assertEqual([r[k] for k in ("43cg", "45g", "46", "9", "16", "18")], [D("0.25"), D("0.75"), D("0.875"), 26, 74, 54])
        self.assertEqual(run(s.compute_it4738, line_22=1000, line_44w=1, line_44e=3)["46"], D("0.333333"))
        self.assertEqual(run(s.compute_it4738, line_31=-3000, participating_investors="1", line_45e=1)["9"], 0)

    def test_it_1140(self):
        r = run(s.compute_it1140, line_14a=40000, line_14b=10000, line_15ba=2000, line_17a=1000, line_21a=9000, line_30w=1, line_30e=2, line_2a=10,
                line_4a=700, line_4b=200, line_12=3)
        self.assertEqual([r[k] for k in ("19a", "23a", "25a", "27a", "25b", "27b", "3a", "7a", "7b", "11", "13")],
                         [41000, 50000, 25000, 750, 5000, 150, 760, 60, -50, 10, 13])
        self.assertEqual(run(s.compute_it1140, line_14a=1000, line_30w=1, line_30e=1)["1a"], 0)
        r = run(s.compute_it1140, trust=True, line_32=5000, line_33c=100, line_35=100, line_4a=200, line_9=20)
        self.assertEqual([r[k] for k in ("37", "39", "8", "10")], [5000, 150, 50, 30])

    def test_columbus_br25(self):
        # 50,000 + (2,000 + 5% x 1,000) - 1,000 - 3,000 loss = 48,050; average of 50% and 25% = 37.5% = 18,018.75 x 2.5% = 450.47.
        r = run(c.compute_columbus_br25, line_x1=50000, line_x4c=2000, line_x5b=1000, line_n5a=5000, line_n5b=1000, line_n5d=3000, apportion=True, line_y1=20,
                line_y2=10, line_c1=10, line_c2=5, line_y4=400, line_c3=100, line_5=500, line_7a=20)
        self.assertEqual([r[k] for k in ("x4b", "x2c", "x3", "n5c", "n5e", "y3", "y1b", "y2b", "y6a", "1", "2", "6", "7", "7b")],
                         [50, 1050, 48050, 4000, 1000, 100, 50, 25, D("37.5"), D("18018.75"), D("450.47"), D("-49.53"), D("49.53"), D("29.53")])
        self.assertEqual(run(c.compute_columbus_br25, line_x1=1000, line_k=200)["1"], 800)

    def test_rita_27(self):
        # AFTI 60,000; Ada 1.65% on 50% and Aberdeen 1% on 25%.
        r = run(c.compute_rita27, line_1=59000, line_w1=1000, federal_form="1065", line_o=1000, line_b=950, municipality_1="Ada", municipality_2="Aberdeen",
                apportion=True, line_s4=100, line_s4a=50, line_s4b=25, line_6a=700, line_v1a=10000, line_8d=40)
        self.assertEqual([r[k] for k in ("w5p", "c", "g", "3biii", "3c", "4", "ta", "ua", "ub", "5", "7a", "8a", "9")],
                         [60000, 50, 1000, 60000, 75, 45000, 30000, 495, 150, 645, 0, 165, 40])
        self.assertEqual((r["7b"], r["8b"]), (55, 0))
        # Ten dollars or less is not due.
        self.assertEqual(run(c.compute_rita27, line_1=1000, municipality_1="Aberdeen")["5"], 0)

    def test_cca(self):
        # 100,000 - 2,000 interest + 100 = 98,100; loss 8,100; 90,000: Cleveland 60% = 54,000 x 2.5% = 1,350; Dalton 40% = 36,000 x 1.5% = 540.
        r = run(c.compute_cca_business, line_1=100000, line_p=2000, line_k=8100, city_1="Cleveland", city_2="Dalton", apportion=True, line_y5=100, line_i1d=60,
                line_i2d=40, line_i1f=1000, line_i2e=600)
        self.assertEqual([r[k] for k in ("b", "3a", "3b", "3c", "4", "f4a", "f7a", "f4b", "f9b", "f7", "f9", "h3a")],
                         [100, 98100, 98100, 8100, 90000, 1350, 350, 540, 60, 350, 60, 90000])
        self.assertEqual(run(c.compute_cca_business, line_1=1000, city_1="Burton", line_i1f=30, credit_overpayments=True)["f8"], 20)

    def test_refusals(self):
        for function, values, words in (
            (s.compute_it4738, {"financial_institution": True}, "financial"),
            (s.compute_it4738, {"line_30": -10}, "3,000"),
            (s.compute_it4738, {}, "everywhere so"),
            (s.compute_it4738, {"line_44w": 2, "line_44e": 1}, "cannot be more"),
            (s.compute_it4738, {"line_44e": 1, "line_12": 1}, "line 11"),
            (s.compute_it4738, {"line_44e": 1, "line_17": 1}, "line 16"),
            (s.compute_it1140, {"financial_institution": True}, "financial"),
            (s.compute_it1140, {"line_32": 1}, "Schedule III"),
            (s.compute_it1140, {"line_30e": 1, "line_9": 1}, "line 8"),
            (c.compute_columbus_br25, {"line_n1d": 1}, "2020"),
            (c.compute_columbus_br25, {"line_n1a": 1, "line_n1d": 1}, "before it"),
            (c.compute_columbus_br25, {"line_y1": 1}, "only when"),
            (c.compute_columbus_br25, {"apportion": True}, "everywhere to"),
            (c.compute_columbus_br25, {"line_3": 1}, "jobs credit"),
            (c.compute_rita27, {}, "once"),
            (c.compute_rita27, {"remote_work_election": True}, "718.021"),
            (c.compute_rita27, {"municipality_1": "Nowhere"}, "not a RITA"),
            (c.compute_rita27, {"municipality_1": "Ada", "municipality_2": "Aberdeen"}, "more than one"),
            (c.compute_rita27, {"municipality_1": "Ada", "line_w1": 1}, "AFTI"),
            (c.compute_rita27, {"municipality_1": "Ada", "line_s1": 1}, "only when"),
            (c.compute_rita27, {"municipality_1": "Ada", "apportion": True, "line_s4": 1, "line_s4b": 1}, "each column"),
            (c.compute_rita27, {"municipality_1": "Ada", "municipality_2": "Aberdeen", "apportion": True, "line_s4": 1, "line_s4a": 1, "line_s4b": 1}, "100 percent"),
            (c.compute_cca_business, {}, "once"),
            (c.compute_cca_business, {"different_losses_by_city": True}, "different losses"),
            (c.compute_cca_business, {"city_1": "Akron"}, "not a CCA"),
            (c.compute_cca_business, {"city_1": "Dalton", "city_2": "Edon"}, "more than one"),
            (c.compute_cca_business, {"city_1": "Dalton", "line_i2e": 5}, "each row"),
            (c.compute_cca_business, {"city_1": "Dalton", "line_y1": 5}, "only when"),
            (c.compute_cca_business, {"city_1": "Dalton", "line_k": 5}, "before it"),
            (c.compute_cca_business, {"city_1": "Dalton", "city_2": "Edon", "apportion": True, "line_y4": 1, "line_i1c": 1, "line_i2c": 1}, "100 percent"),
        ):
            with self.subTest(words=words, values=values), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
