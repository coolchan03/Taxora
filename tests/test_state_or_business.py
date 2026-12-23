"""Hand-worked checks of the Oregon business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_or_business as s
from test_state_mo_schedules import keys as run


class OregonBusinessTests(unittest.TestCase):
    def test_or_ap(self):
        # 300,000 / 900,000 = 33.3333%; (100,000 - 10,000) x 33.3333% = 30,000; + 1,000 - 5,000.
        r = run(s.compute_or_ap, line_13=200000, line_14=100000, line_22b=900000, line_t1=100000, line_t2=10000, line_t7=1000, line_t10a=5000)
        self.assertEqual([r[k] for k in ("22a", "23", "t4", "t6", "t9", "t12")], [300000, D("33.3333"), 90000, 30000, 31000, 26000])
        # Property 50%, payroll none, sales 20% twice: 90 / 3.
        r = run(s.compute_or_ap, line_1a=60, line_5a=10, line_1b=100, line_13=20, line_22b=100, utility_or_telecommunications_election=True)
        self.assertEqual((r["9a"], r["23"]), (50, 30))

    def test_or_20(self):
        # 1,200,000 + 10,000 - 10,000 - 100,000 = 1,100,000: 66,000 + 7,600 = 73,600; minimum on 2,500,000 of sales is 1,500.
        r = run(s.compute_or_20, line_n=2500000, line_1=1200000, line_2=10000, line_4=10000, line_6=100000, line_17=600, line_19=1000, line_e1=70000,
                line_e7=2500, line_27=20, line_33=80)
        self.assertEqual([r[k] for k in ("9", "10", "13", "14", "18", "20", "22", "23", "26", "30", "32", "34")],
                         [1100000, 73600, 1500, 73600, 73000, 72000, 72000, 72500, 500, 20, 480, 400])
        r = run(s.compute_or_20, line_n=499999, line_1=-50, line_17=500)
        self.assertEqual([r[k] for k in ("8", "13", "22", "31")], [100, 150, 150, 150])
        r = run(s.compute_or_20, line_1=5000, line_9=1000, apportioned=True, oregon_percent="20", exempt_from_minimum_tax=True)
        self.assertEqual([r[k] for k in ("5", "8", "10", "13", "22")], [5000, 20, 66, 0, 66])
        for sales, tax in ((500000, 500), (1000000, 1000), (3000000, 2000), (5000000, 4000), (7000000, 7500), (10000000, 15000), (25000000, 30000),
                           (50000000, 50000), (75000000, 75000), (99999999, 75000), (100000000, 100000)):
            self.assertEqual(run(s.compute_or_20, line_n=sales)["13"], tax)

    def test_or_20_inc(self):
        r = run(s.compute_or_20_inc, line_1=90000, line_7=10000, line_11=100, line_18=600, line_21=70, oregon_percent="11.1111")
        self.assertEqual([r[k] for k in ("5", "8", "12", "16", "20", "24", "25", "26")], [90000, 660, 560, 560, 40, 70, 30, 0])
        self.assertEqual(run(s.compute_or_20_inc, line_1=1000, apportioned=False)["8"], 66)

    def test_or_20_s(self):
        r = run(s.compute_or_20_s, line_j=80000, line_s1=10, line_s5=20, line_s8=5, line_e1=150)
        self.assertEqual([r[k] for k in ("8", "11", "18", "20", "s4", "s9")], [0, 150, 150, 0, 10, 25])
        # Built-in gain 20,000 less 5,000 loss at 6.6% = 990.
        r = run(s.compute_or_20_s, line_1a=20000, line_5=5000, line_15=300, line_17=10)
        self.assertEqual([r[k] for k in ("7", "8", "12", "16", "18", "26")], [15000, 990, 990, 690, 700, 700])
        self.assertEqual(run(s.compute_or_20_s, income_tax_filer=True)["18"], 0)

    def test_or_65_and_asc_corp(self):
        r = run(s.compute_or_65, did_business_in_oregon=True, oregon_income_or_resident_partners=True, line_p=200, line_8a=158, line_8b=30)
        self.assertEqual([r[k] for k in ("3a", "3b", "3c", "3d")], [150, 200, 0, 50])
        self.assertEqual(run(s.compute_or_65, did_business_in_oregon=True)["3a"], 0)
        r = run(s.compute_or_asc_corp, line_a1=100, line_a2=7, line_a3=101, line_a4=3, line_d1=800, line_d2=50, line_d4=20, line_d5=801, line_d7=9, line_d8=9)
        self.assertEqual((r["a21"], r["d21"], r["c7"]), (10, 29, 0))

    def test_or_21(self):
        # The two examples of the instructions: 425,000 gives 39,825; 180,000 gives 16,200.
        r = run(s.compute_or_21, line_6=400000, line_10=25000, line_24=35000, line_27=352)
        self.assertEqual([r[k] for k in ("22", "23", "25", "30")], [425000, 39825, 4825, 5177])
        r = run(s.compute_or_21, line_6=360000, line_24=16300, line_32=40, apportioned=True, oregon_percent="50")
        self.assertEqual([r[k] for k in ("23", "26", "31", "33")], [16200, 100, 100, 60])

    def test_refusals(self):
        for function, values, words in (
            (s.compute_or_ap, {}, "line 22b"),
            (s.compute_or_ap, {"utility_or_telecommunications_election": True}, "needs property"),
            (s.compute_or_ap, {"line_5a": 5}, "line 5 cannot"),
            (s.compute_or_ap, {"line_13": 5}, "22b"),
            (s.compute_or_20, {"oregon_percent": "50"}, "only when income is apportioned"),
            (s.compute_or_20, {"oregon_percent": "101", "apportioned": True}, "between 0 and 100"),
            (s.compute_or_20, {"line_6": 5, "apportioned": True}, "10a"),
            (s.compute_or_20, {"line_9": 5}, "only from Schedule OR-AP"),
            (s.compute_or_20, {"line_11": 5}, "line 10"),
            (s.compute_or_20, {"line_33": 5}, "refund available"),
            (s.compute_or_20_inc, {"line_7": 5, "apportioned": False}, "only from Schedule OR-AP"),
            (s.compute_or_20_s, {"line_5": 5}, "built-in gains"),
            (s.compute_or_20_s, {"line_1a": 5, "line_5": 5, "apportioned": True}, "10a"),
            (s.compute_or_20_s, {"line_7": 5}, "only from Schedule OR-AP"),
            (s.compute_or_20_s, {"line_9": 5}, "line 8"),
            (s.compute_or_20_s, {"line_15": 5}, "above the minimum tax"),
            (s.compute_or_65, {"line_8b": 5}, "go together"),
            (s.compute_or_21, {"line_6": -5}, "not filed when line 22"),
            (s.compute_or_21, {"line_6": 5, "line_17": 5}, "line 21 equals line 17"),
            (s.compute_or_21, {"line_6": 5, "line_32": 5}, "refund on line 31"),
            (s.compute_or_asc_corp, {"line_a1": 5, "line_a2": 5}, "three digits"),
            (s.compute_or_asc_corp, {"line_d4": 5}, "credit available"),
        ):
            with self.subTest(words=words, function=function.__name__), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
