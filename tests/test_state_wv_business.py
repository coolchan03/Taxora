"""Hand-worked checks of the West Virginia business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_wv_business as s
from test_state_mo_schedules import keys as run


class WestVirginiaBusinessTests(unittest.TestCase):
    def test_cit_120_in_state(self):
        # 100,000 + 6,000 - 1,000 = 105,000; allowance 10% = 10,500; 94,500 less loss 4,500 = 90,000 x 6.5% = 5,850.
        r = run(s.compute_cit_120, line_1=100000, line_b3=6000, line_b13=1000, line_g1=50, line_g6=500, line_l=4500, line_k=850, line_10=10, line_14=5000,
                line_18a=30, line_21=5)
        self.assertEqual([r[k] for k in ("g7", "g8", "g9", "b24", "s4", "s6", "s8", "s10", "s12", "9", "12", "19", "20", "23", "26")],
                         [D("0.1"), 105000, 10500, 11500, 94500, 90000, 90000, 5850, 5000, 5000, 5010, 5030, 0, 5, 20])

    def test_cit_120_multistate(self):
        r = run(s.compute_cit_120, line_1=100000, line_o=20000, line_w=5000, line_r=1000, multistate=True, wv_factor="0.25", line_l=20000)
        self.assertEqual([r[k] for k in ("t6", "t8", "t10", "t12", "t14", "t16", "20")], [80000, 20000, 25000, 5000, 6000, 390, 390])
        # Losses from before 2018 have no 80 percent limit.
        self.assertEqual(run(s.compute_cit_120, line_1=1000, line_l=1000, losses_from_before_2018="1000")["s8"], 0)
        self.assertEqual(run(s.compute_cit_120, line_1=-1000)["s10"], 0)

    def test_allocation_and_credits(self):
        r = run(s.compute_cit_120apt, line_e1a=100, line_e1b=40, line_v3a=-10, line_v8=30, line_v10=5, line_v12=1, line_f1a=1, line_f1b=3)
        self.assertEqual([r[k] for k in ("e1c", "e9c", "v9c", "v13", "f1c")], [60, 60, 20, 16, D("0.333333")])
        self.assertEqual(run(s.compute_pte_100apt, line_f2a=1, line_f2b=4)["f2c"], D("0.25"))
        r = run(s.compute_cit_120tc, line_1a=100, line_1b=60, line_24a=5)
        self.assertEqual((r["25a"], r["25b"]), (105, 60))
        self.assertEqual(run(s.compute_pte_100tc, line_20a=7, line_20b=7)["21b"], 7)

    def test_pte_100(self):
        # 50,000 at 0.4 = 20,000: composite 5,000 x 4.82% = 241; other nonresident 1,000 = 48.
        r = run(s.compute_pte_100, line_a1=52000, line_a3=3000, line_b2=1000, multistate=True, wv_factor="0.4", line_7a=5000, line_8a=1000, line_9=4000,
                line_13=300, line_25=1)
        self.assertEqual([r[k] for k in ("a7", "a11", "10", "6", "7b", "8b", "11", "24", "26")], [50000, 20000, 20000, 10000, 241, 48, 289, 11, 10])
        self.assertEqual(run(s.compute_pte_100, line_a1=500)["6"], 500)

    def test_refusals(self):
        for function, values, words in (
            (s.compute_cit_120, {"wv_factor": "50", "multistate": True}, "between 0 and 1"),
            (s.compute_cit_120, {"wv_factor": "0.5"}, "only to multistate"),
            (s.compute_cit_120, {"line_b4": 5, "multistate": True}, "lines 4 and 20"),
            (s.compute_cit_120, {"line_o": 5}, "allocated only"),
            (s.compute_cit_120, {"line_1": 1000, "line_l": 801}, "80 percent"),
            (s.compute_cit_120, {"line_k": 5}, "the tax"),
            (s.compute_cit_120, {"line_25": 5}, "line 24"),
            (s.compute_cit_120, {"line_g1": 5}, "total assets"),
            (s.compute_cit_120apt, {}, "use one part"),
            (s.compute_pte_100apt, {"line_f1b": 5, "line_f2b": 5}, "use one part"),
            (s.compute_cit_120apt, {"line_f1b": 5, "line_f1a": 6}, "everywhere amount"),
            (s.compute_cit_120tc, {"line_1b": 5}, "credit calculated"),
            (s.compute_pte_100, {"line_a8": 5}, "allocated only"),
            (s.compute_pte_100, {"line_a1": 5, "line_9": 6}, "more than the West Virginia income"),
            (s.compute_pte_100, {"line_18": 6}, "line 17"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
