"""Hand-worked checks of the Indiana business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_in_business as s
from test_state_mo_schedules import keys as run


class IndianaBusinessTests(unittest.TestCase):
    def test_schedule_e(self):
        r = run(s.compute_schedule_e, line_1a=1000, line_6a=500, line_8b=4500)
        self.assertEqual((r["8a"], r["9"]), (1500, D("33.33")))

    def test_it20(self):
        # 100,000 - 5,000 + 2,000 - 1,000 = 96,000; less 6,000 nonbusiness = 90,000 x 33.33% = 29,997 + 1,003 = 31,000 - 1,000 = 30,000 x 4.9%.
        r = run(s.compute_it20, line_1=100000, line_2=5000, line_4=2000, line_5=-1000, line_14=6000, line_18=1003, line_20=1000, line_24=30, line_26=470,
                line_34a=500, line_34d=700, line_36=100, line_42=10, line_48=5, indiana_percent="33.33")
        self.assertEqual([r[k] for k in ("11", "15", "17", "19", "22", "23", "33", "40", "46", "47")],
                         [96000, 90000, 29997, 31000, 30000, 1470, 1030, 1300, 260, 255])
        r = run(s.compute_it20, line_1=10000, line_43=3)
        self.assertEqual((r["41"], r["45"]), (490, 493))
        self.assertEqual(run(s.compute_it20, line_1=-9)["23"], 0)

    def test_it20nol(self):
        r = run(s.compute_it20nol, line_1=-50000, line_9=1000, line_a1=4000, line_a2=5000, indiana_percent="50")
        self.assertEqual([r[k] for k in ("8", "10", "b1", "b2", "b20")], [-25000, -24000, 20000, 15000, 15000])

    def test_it20s_and_it65(self):
        r = run(s.compute_it20s, line_1=80000, line_2a=-500, line_7=20000, line_10=1000, line_15=600, line_16=900, line_19=3000, indiana_percent="50")
        self.assertEqual([r[k] for k in ("3", "9", "11", "13", "17", "24", "28")], [79500, 10000, 9000, 441, 1941, -1059, 1059])
        r = run(s.compute_it65, line_1=5, line_2d=5, line_5=20, line_6a=100, line_6c=200, line_9=50, line_15=1)
        self.assertEqual([r[k] for k in ("3", "6d", "7", "14", "17", "18")], [10, 300, 320, 270, 271, 0])

    def test_owner_schedules(self):
        r = run(s.compute_composite, line_c1=10000, line_e1=100, line_f1=20, line_c2=1000, line_e2=50, line_f2=5, line_c3=-10, line_14g=1)
        self.assertEqual([r[k] for k in ("d1", "g1", "g2", "13d", "13g", "15")], [300, 220, 5, 330, 225, 226])
        r = run(s.compute_ptet, line_c1=10000, line_c21=1000, line_23=5)
        self.assertEqual((r["22"], r["24"]), (330, 335))

    def test_refusals(self):
        for function, values, words in (
            (s.compute_schedule_e, {"line_1a": 5}, "line 8B"),
            (s.compute_it20, {"line_1": 100, "line_20": 101}, "line 19"),
            (s.compute_it20, {"line_1": 100, "line_25": 6}, "more than the tax"),
            (s.compute_it20, {"line_48": 6}, "overpayment"),
            (s.compute_it20, {"indiana_percent": "100.5"}, "between 0 and 100"),
            (s.compute_it20nol, {"line_1": -5, "line_a3": 6}, "more loss than is left"),
            (s.compute_it20s, {"line_10": 6}, "line 9"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
