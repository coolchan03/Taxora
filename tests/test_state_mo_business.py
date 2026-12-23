"""Hand-worked checks of the Missouri business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_mo_business as s
from test_state_mo_schedules import keys as run


class MissouriBusinessTests(unittest.TestCase):
    def test_1120(self):
        # 200,000 + 10,000 state tax + (3,000 - 600) - 5,000 refund = 207,400; federal tax 42,000 x 50% = 21,000; 186,400 x 25% = 46,600 at 4% = 1,864.
        r = run(s.compute_mo_1120, line_1=200000, line_2=10000, line_a1a=3000, line_a1b=600, line_b5=5000, line_c1=42000, line_18=2500, line_g2=20,
                line_26=100, line_29a=7, multistate=True, missouri_percent="25")
        self.assertEqual([r[k] for k in ("3", "5", "6", "7", "8", "9", "14", "16", "24", "25", "27", "30")],
                         [2400, 5000, 207400, 21000, 186400, 46600, 1864, 1864, 636, 20, 516, 7])
        # Consolidated federal, separate Missouri: 40,000 / 160,000 = .25 x (20,000 + 2,000) x 50%.
        r = run(s.compute_mo_1120, line_1=40000, line_c1=20000, line_c2=2000, line_c4=40000, line_c5=160000)
        self.assertEqual([r[k] for k in ("c3", "c6", "7", "13", "14", "28", "30")], [11000, 2750, 2750, 37250, 1490, 1490, 1490])
        self.assertEqual(run(s.compute_mo_1120, line_1=-5000)["13"], 0)

    def test_percentages(self):
        self.assertEqual(run(s.compute_mo_mss, line_1=1, line_2=3)["3"], D("33.333"))
        self.assertEqual(run(s.compute_mo_ms, line_m1=50, line_m2=200)["3"], 25)
        # (100,000 + 20,000 - 10,000) x 40% = 44,000 + 6,000 - 8,000 = 42,000 of 100,000.
        r = run(s.compute_mo_ms, line_1=400, line_2=1000, line_4=100000, line_5=20000, line_7=10000, line_9=6000, line_10=8000)
        self.assertEqual([r[k] for k in ("6", "8", "11", "12")], [120000, 44000, 42000, 42])
        r = run(s.compute_mo_ms_pte, line_1=400, line_2=1000, line_4=100000, line_5=10000, line_7=6000)
        self.assertEqual([r[k] for k in ("6", "8", "9")], [36000, 42000, 42])

    def test_mo_c(self):
        # 10,000 x 50% + 1,000 x 23.3% = 5,233 of 11,000 leaves 5,767; 767 nonapportionable; 5,000 x 30% + 500.
        r = run(s.compute_mo_c, line_1a=12000, line_1b=10000, line_4a=1000, line_4b=1000, line_25=767, line_29=500, missouri_percent="30")
        self.assertEqual([r[k] for k in ("1d", "4d", "22", "23", "24", "26", "28", "30")], [5000, 233, 11000, 5233, 5767, 5000, 1500, 2000])

    def test_adjustments(self):
        r = run(s.compute_mo_1120s, line_1a=5000, line_1b=1000, line_4=200, line_6a=900, line_6b=500, line_11=300)
        self.assertEqual([r[k] for k in ("1", "5", "6", "12", "13", "14")], [4000, 4200, 400, 700, 3500, 0])
        r = run(s.compute_mo_1065, line_2a=100, line_7=400, line_9=50)
        self.assertEqual([r[k] for k in ("5", "10", "11", "12")], [100, 450, 0, 350])
        r = run(s.compute_owner_adjustments, line_t=100, line_p1=33, line_p2=33, line_p3=34)
        self.assertEqual([r[k] for k in ("a1", "a2", "a3", "pt")], [33, 33, 34, 100])

    def test_nonresident(self):
        # The instruction example: 20,000 of business income, 16,000 (80%) from Missouri, a 60% partner: 12,000 and 9,600.
        r = run(s.compute_mo_nrp, line_p1a=20000, line_p1b=16000, line_p1d=12000, line_q11a=500, line_q11d=300, missouri_percent="10")
        self.assertEqual([r[k] for k in ("p1c", "p1e", "q11b", "q11c", "q11e")], [80, 9600, 50, 10, 30])
        r = run(s.compute_mo_nrp, line_r1a=1000, line_r1b=100, line_r1m=400, line_r2a=300, line_r2m=100, line_r9a=250, line_r10a=50, line_r9m=80)
        self.assertEqual([r[k] for k in ("r1ca", "r3a", "r8a", "r11a", "r12", "r13")], [900, 600, 600, 200, 400, 220])
        r = run(s.compute_mo_nrs, line_p1a=-1000, line_p1b=-250, line_p1d=-500, line_p4a=80, line_p4d=40, missouri_percent="50")
        self.assertEqual([r[k] for k in ("p1c", "p1e", "p4b", "p4e")], [25, -125, 40, 20])

    def test_pte(self):
        # 300,000 + 8,000 (9,000 less 1,000 city tax) - 3,000 = 305,000; less 61,000, 4,000 and 40,000 = 200,000 at 4.7% = 9,400 - 400.
        r = run(s.compute_mo_pte, line_1=300000, line_a1a=9000, line_a1b=1000, line_a7=3000, line_6=61000, line_7=4000, line_8=40000, line_11=400,
                line_14=9500, line_21=100, line_g1=50)
        self.assertEqual([r[k] for k in ("2", "3", "4", "5", "9", "10", "12", "19", "20", "22", "23", "24")],
                         [8000, 3000, 305000, 305000, 200000, 9400, 9000, 9500, 500, 50, 350, 0])
        r = run(s.compute_mo_pte, line_1=100000, multistate=True, missouri_percent="12.345")
        self.assertEqual([r[k] for k in ("5", "10", "24")], [12345, 580, 580])

    def test_refusals(self):
        cases = [
            (s.compute_mo_ms, {"line_1": 5, "line_2": 9, "line_m1": 1, "line_m2": 2}, "not both"),
            (s.compute_mo_ms, {"line_1": 5}, "line 2"),
            (s.compute_mo_ms, {"line_1": 5, "line_2": 9, "line_5": 10}, "above zero"),
            (s.compute_mo_ms, {"line_1": 5, "line_2": 9, "line_4": 10, "line_10": 10}, "line 5"),
            (s.compute_mo_ms_pte, {"line_1": 5, "line_2": 9, "line_5": 10}, "above zero"),
            (s.compute_mo_c, {"line_1b": 5}, "column A"),
            (s.compute_mo_c, {"line_25": 5}, "line 24"),
            (s.compute_mo_c, {"line_29": 5}, "line 25"),
            (s.compute_mo_1120, {"line_a1a": 900, "line_a1b": 499}, "under .500"),
            (s.compute_mo_1120, {"line_c4": 5}, "line 5"),
            (s.compute_mo_1120, {"missouri_percent": "5"}, "more than one state"),
            (s.compute_mo_1120, {"missouri_percent": "101", "multistate": True}, "between 0 and 100"),
            (s.compute_mo_1120, {"line_22": 5}, "line 21"),
            (s.compute_mo_1120, {"line_26": 5}, "needs an overpayment"),
            (s.compute_mo_1120, {"line_g1": 5}, "separate remittance"),
            (s.compute_mo_1120, {"line_18": 5, "line_26": 6}, "more than the overpayment"),
            (s.compute_mo_1120s, {"line_1b": 5}, "line 1a"),
            (s.compute_owner_adjustments, {"line_p1": 99}, "100 whole percent"),
            (s.compute_mo_nrs, {"line_p1a": 5, "line_p1b": 6}, "column a"),
            (s.compute_mo_nrp, {"line_r1b": 6}, "line 1a"),
            (s.compute_mo_nrp, {"line_r10a": 6}, "line 9"),
            (s.compute_mo_pte, {"line_a1b": 6}, "line 1a"),
            (s.compute_mo_pte, {"missouri_percent": "5"}, "more than one state"),
            (s.compute_mo_pte, {"line_8": 5}, "after line 7"),
            (s.compute_mo_pte, {"line_18": 5}, "line 17"),
            (s.compute_mo_pte, {"line_21": 5}, "more than the overpayment"),
        ]
        for function, values, words in cases:
            with self.subTest(words=words, function=function.__name__), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
