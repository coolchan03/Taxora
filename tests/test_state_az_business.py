"""Hand-worked checks of the Arizona business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_az_business as s
from test_state_mo_schedules import keys as run


class ArizonaBusinessTests(unittest.TestCase):
    def test_apportionment(self):
        # The booklet's rounding example: 123,456 / 789,654 = .156342.
        self.assertEqual(run(s.compute_apportionment, line_s1a=123456, line_s4b=789654, sales_factor_only=True)["x"], D(".156342"))
        # property (100+20-10+40)/600 = .25; payroll .5; sales 2 x 100/400 = .5; total 1.25 / 4.
        r = run(s.compute_apportionment, line_p1a=100, line_p3a=20, line_p5a=10, line_r1a=40, line_p1b=600, line_w1a=5, line_w1b=10, line_s3a=100, line_s4b=400)
        self.assertEqual([r[k] for k in ("p6a", "r2a", "r2c", "s5a", "s5c", "t", "x")], [110, 150, D(".25"), 200, D(".5"), D("1.25"), D(".3125")])
        self.assertEqual(run(s.compute_apportionment, line_w1a=5, line_w1b=10, line_s3a=100, line_s4b=400)["x"], D(".333333"))   # 1.0 / 3
        self.assertEqual(run(s.compute_apportionment, line_s3a=100, line_s4b=400)["x"], D(".25"))

    def test_120(self):
        # 100,000 + 5,000 - 25,000 = 80,000 at 4.9% = 3,920; paid 3,500, penalty 10.
        r = run(s.compute_120, line_1=100000, line_a2=5000, line_b1=25000, line_24a=3000, line_23=500, line_28=10)
        self.assertEqual([r[k] for k in ("5", "13", "16", "21", "26", "30")], [80000, 80000, 3920, 3920, 420, 430])
        # (80,000 - 5,000) x .5 = 37,500 + 2,500 = 40,000 - 10,000 = 30,000 -> 1,470.
        r = run(s.compute_120, line_1=80000, line_c1a=5000, line_d1b=2500, line_14=10000, line_24a=1600, line_29=30, line_32=50, multistate=True,
                apportionment_ratio="0.5")
        self.assertEqual([r[k] for k in ("7", "10", "12", "15", "16", "27", "31", "33")], [5000, 37500, 40000, 30000, 1470, 130, 100, 50])
        self.assertEqual(run(s.compute_120, line_1=-1)["16"], 50)

    def test_120s(self):
        r = run(s.compute_120s, line_1=5000)
        self.assertEqual((r["12"], r["19"]), (0, 0))
        self.assertEqual(run(s.compute_120s, line_2=100)["12"], 50)
        # 200,000: resident 50% = 100,000; nonresident 30% = 60,000; part-year 10% = 20,000 (12,000 in state); 10% out.
        # 112,000 x 2.5% = 2,800; (60,000 + 8,000) x .25 = 17,000 x 2.5% = 425.
        r = run(s.compute_120s, line_1=200000, line_43a=12000, line_22=3000, line_32=5, multistate=True, apportionment_ratio=".25", pte_election=True,
                resident_share=".5", nonresident_share=".3", part_year_share=".1", opted_out_or_ineligible_share=".1")
        self.assertEqual([r[k] for k in ("39", "41", "43b", "45", "47", "50", "51", "52", "28", "33")],
                         [100000, 60000, 8000, 20000, 2800, 17000, 425, 3225, 225, 230])

    def test_165(self):
        r = run(s.compute_165, line_1=90000, line_a1=20000, line_b1=8000, line_b3=2000, line_7=100)
        self.assertEqual([r[k] for k in ("2", "4", "5", "6")], [20000, 10000, 100000, 10000])
        r = run(s.compute_165, line_1=100000, line_9=1, pte_election=True, resident_share=".666667", nonresident_share=".333333", line_27=2600)
        # 66,667.33 -> 66,667 and 33,334 (33,333.6): together 100,001.
        self.assertEqual([r[k] for k in ("12", "14", "18", "20", "24", "25", "38")], [66667, 33334, 0, 1667, 833, 2500, 100])

    def test_refusals(self):
        for function, values, words in (
            (s.compute_apportionment, {}, "needs property"),
            (s.compute_apportionment, {"line_s1a": 5}, "more than sales everywhere"),
            (s.compute_apportionment, {"sales_factor_only": True}, "needs sales"),
            (s.compute_apportionment, {"sales_factor_only": True, "line_w1a": 5}, "leave the property"),
            (s.compute_120, {"line_c3": 5}, "multistate corporations only"),
            (s.compute_120, {"line_14": 5}, "line 13"),
            (s.compute_120, {"line_19": 51}, "line 18"),
            (s.compute_120, {"line_32": 51}, "the overpayment"),
            (s.compute_120, {"multistate": True, "apportionment_ratio": "50"}, "between 0 and 1"),
            (s.compute_120s, {"line_5": 5}, "multistate S corporations only"),
            (s.compute_120s, {"line_43a": 5}, "only for the PTE election"),
            (s.compute_120s, {"line_15": 5}, "line 14"),
            (s.compute_120s, {"line_25": 5}, "line 24"),
            (s.compute_120s, {"pte_election": True, "resident_share": ".9"}, "add up to 1"),
            (s.compute_165, {"apportionment_ratio": ".5"}, "multistate partnerships only"),
            (s.compute_165, {"line_27": 5}, "only for the PTE election"),
            (s.compute_165, {"line_30": 5, "pte_election": True, "resident_share": "1"}, "line 29"),
        ):
            with self.subTest(words=words, function=function.__name__), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
