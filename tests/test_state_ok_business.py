"""Hand-worked checks of the Oklahoma business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_ok_business as s
from test_state_mo_schedules import keys as run


class OklahomaBusinessTests(unittest.TestCase):
    def test_512_direct(self):
        # Oklahoma column: 90,000 - 40,000 + 500 state interest = 50,500 less 10,000 wages = 40,500 less 500 loss = 40,000 x 4% = 1,600.
        r = run(s.compute_512, line_a1a=90000, line_a2a=40000, line_a14a=10000, line_a1b=90000, line_a2b=40000, line_b6b=500, line_a14b=10000,
                line_a31b=500, line_3=100, line_5=1700, line_13=50, line_14=5)
        self.assertEqual([r[k] for k in ("a32a", "a12b", "1", "n", "2", "4", "12", "15", "16")], [40000, 50500, 40000, 500, 1600, 1500, 200, 55, 145])

    def test_512_unitary_accrual(self):
        # The packet's example: 100,000 of income with 3,000 of credits leaves 99,038 taxable and 3,962 of tax.
        r = run(s.compute_512, unitary_business=True, line_a10a=400000, line_f7a=1, line_f7b=4, line_f10a=1, line_f14b=4, line_3=3000)
        self.assertEqual([r[k] for k in ("f9c", "f15", "f16", "c6", "c8", "c9", "1", "2", "4", "17")],
                         [25, 50, 25, 100000, 100000, 962, 99038, 3962, 962, 962])

    def test_512s(self):
        # Trade income 30,000 + 1,000 interest - 2,000 contributions = 29,000; apportioned at (50% + 100%) / 2 = 75% = 21,750 + 250.
        r = run(s.compute_512s, unitary_business=True, line_a1a=50000, line_a9a=20000, line_i1a=1000, line_b13a=2000, line_c7a=250, line_f1a=5, line_f1b=2,
                line_f5b=1, line_f7a=10, line_f7b=10, line_1a=11000, line_1c=1000, line_19a=20)
        self.assertEqual([r[k] for k in ("a23a", "b1a", "b11a", "b18a", "f6b", "f16", "c8", "b18b", "1", "2a", "17", "20")],
                         [30000, 30000, 31000, 29000, 10, 75, 22000, 22000, 10000, 400, 400, 420])
        r = run(s.compute_512s, electing_entity=True, line_e1=5000, line_2b=237, line_a1b=100, line_i2b=5)
        self.assertEqual([r[k] for k in ("1", "2", "b18b")], [5000, 237, 105])

    def test_514(self):
        r = run(s.compute_514, line_a1b=1000, line_a8b=50, line_a22b=30, line_i7b=-20, line_b9b=100, line_1=900, line_2a=36, line_5=50, line_13=10, line_16=0)
        self.assertEqual([r[k] for k in ("a9b", "a24b", "b7b", "b15b", "4", "12", "14", "18")], [1050, 1020, 1000, 900, 36, 14, 4, 0])

    def test_514pt(self):
        # 10,000 at 4.75% = 475, 40 percent in Oklahoma = 190; the corporation pays 4% of 5,000 = 200.
        r = run(s.compute_514pt, line_b1=11000, line_c1=-1000, line_f1=4000, line_f2=5000, entity_partners="2")
        self.assertEqual([r[k] for k in ("d1", "e1", "g1", "h1", "h2", "j", "k")], [10000, 475, 40, 190, 200, 9000, 390])
        self.assertEqual(run(s.compute_514pt, line_b1=100, line_f1=900)["g1"], 100)

    def test_refusals(self):
        for function, values, words in (
            (s.compute_512, {"consolidated": True}, "512-TI"),
            (s.compute_512, {"line_f7b": 5}, "Turn on unitary"),
            (s.compute_512, {"line_c3a": 5}, "Part 2 is for"),
            (s.compute_512, {"unitary_business": True, "line_f7b": 5, "line_a1b": 5}, "column B blank"),
            (s.compute_512, {"unitary_business": True}, "needs property"),
            (s.compute_512, {"unitary_business": True, "line_f7b": 5, "line_f7a": 6}, "between zero"),
            (s.compute_512, {"unitary_business": True, "line_f7b": 5, "line_c7e": 6}, "before it"),
            (s.compute_512, {"line_a31b": 5}, "line 30"),
            (s.compute_512, {"line_3": 5}, "line 2"),
            (s.compute_512, {"line_14": 5}, "donations"),
            (s.compute_512s, {"line_2b": 5}, "587-PTE"),
            (s.compute_512s, {"line_c3a": 5}, "Part 4 is for"),
            (s.compute_512s, {"unitary_business": True, "line_f7b": 5, "line_i1b": 5}, "column B blank"),
            (s.compute_514, {"line_2a": 5, "line_2b": 5}, "not both"),
            (s.compute_514, {"line_13": 5}, "line 12"),
            (s.compute_514pt, {"entity_partners": "x"}, "row number"),
            (s.compute_514pt, {"entity_partners": "1", "line_b1": 5}, "only column F"),
        ):
            with self.subTest(words=words, values=values), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
