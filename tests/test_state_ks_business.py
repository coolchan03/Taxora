"""Hand-worked checks of the Kansas business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_ks_business as s
from test_state_mo_schedules import keys as run


class KansasBusinessTests(unittest.TestCase):
    def test_k_120(self):
        # 200,000 + 10,000 - 10,000 = 200,000; 50% = 100,000: 3,500 + 1,500 = 5,000.
        r = run(s.compute_k_120, line_1=200000, line_3=10000, line_9=10000, kansas_percent="50", line_c10=600, line_c40=100, line_34=4500, line_44=10, line_48=90)
        self.assertEqual([r[k] for k in ("8", "17", "21", "28", "29", "30", "31", "32", "33", "37", "40", "46", "47")],
                         [10000, 200000, 100000, 100000, 3500, 1500, 5000, 600, 4400, 100, 4600, 190, 100])
        r = run(s.compute_k_120, line_1=50000, line_26=10000, line_42=5, line_43=6, line_44=7)
        self.assertEqual([r[k] for k in ("30", "33", "41", "45", "46")], [0, 1400, 1400, 1418, 0])
        r = run(s.compute_k_120, line_27=80000, combined_tax_from_k_121="3700", line_c1=5000)
        self.assertEqual([r[k] for k in ("28", "31", "32", "33")], [80000, 3700, 3700, 0])
        self.assertEqual(run(s.compute_k_120, line_1=-5)["28"], 0)

    def test_k_120s(self):
        r = run(s.compute_k_120s, line_1=100000, line_2a=5000, line_2b=5000, kansas_percent="40")
        self.assertEqual([r[k] for k in ("18", "22", "26", "27", "28", "32")], [100000, 40000, 40000, 40000, 0, 0])
        # Kansas 40,000 + 25% of the other 60,000 = 55,000 x 5.58% = 3,069.
        r = run(s.compute_k_120s, line_1=100000, kansas_percent="40", elects_entity_tax=True, tax_residents_on_all_income=True, kansas_resident_percent="25",
                line_33=3100, line_46=31)
        self.assertEqual([r[k] for k in ("29", "30", "31", "32", "44", "45")], [40000, 15000, 55000, 3069, 31, 0])

    def test_apportionment(self):
        # Property 100 + 8 x 10 = 180 of 400; payroll 1 of 4; sales 30 of 100.
        values = dict(line_p1a=80, line_p1b=120, line_p1c=300, line_p1d=520, line_p5c=10, line_p5d=10, line_r1a=10, line_w1a=1, line_w1b=4, line_s1a=20,
                      line_s6a=10, line_s0b=80, line_s6b=20)
        r = run(s.compute_k_120as, **values)
        self.assertEqual([r[k] for k in ("p7a", "p9a", "p9b", "p10", "w7", "s13", "d1", "e")], [100, 180, 400, 45, 25, 30, 100, D("33.3333")])
        r = run(s.compute_k_120s_as, qualified_two_factor_election=True, **values)
        self.assertEqual((r["d2"], r["e"]), (75, D("37.5")))
        self.assertEqual(run(s.compute_k_120as, line_s1a=1, line_s0b=4)["e"], 25)

    def test_refusals(self):
        for function, values, words in (
            (s.compute_k_120, {"kansas_percent": "101"}, "between 0 and 100"),
            (s.compute_k_120, {"combined_tax_from_k_121": "5"}, "line 27"),
            (s.compute_k_120, {"line_26": 5, "line_27": 5}, "Schedule K-121"),
            (s.compute_k_120, {"line_26": 5}, "line 25"),
            (s.compute_k_120, {"line_42": 5}, "balance due"),
            (s.compute_k_120, {"line_38": 5, "line_48": 5}, "prepayments"),
            (s.compute_k_120s, {"tax_residents_on_all_income": True}, "box O"),
            (s.compute_k_120s, {"line_27": 5}, "without the election"),
            (s.compute_k_120as, {}, "needs total company"),
            (s.compute_k_120as, {"line_p5a": 5}, "construction in progress"),
            (s.compute_k_120s_as, {"line_s1a": 5, "line_s0b": 1}, "total company column"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
