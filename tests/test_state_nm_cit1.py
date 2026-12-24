"""Hand-worked checks of the New Mexico corporate return."""
import unittest
from decimal import Decimal as D

from taxora import state_nm_cit1 as s
from test_state_mo_schedules import keys as run


class NewMexicoCorporateTests(unittest.TestCase):
    def test_multistate(self):
        # 200,000 + 1,000 - 3,000 - 2,000 foreign = 196,000; 6,000 of rent is allocated, 190,000 x 30% = 57,000 + 4,000 = 61,000.
        # Factors 20%, 40%, 30%: property (100 + 8 x 50 = 500; 20 + 8 x 10 = 100). Less 1,000 loss = 60,000 x 5.9% = 3,540 + 50.
        r = run(s.compute, apportionment="three_factor", line_1=200000, line_2=1000, line_6=3000, line_c1=1500, line_c4=500, line_b3a=7000, line_b3b=1000,
                line_b3d=4000, line_a1a=100, line_a1b=20, line_a4a=50, line_a4b=10, line_a6a=1000, line_a6b=400, line_a7a=10000, line_a7b=3000, line_17=1000,
                line_21=540, line_27=3000, line_32=2, line_33=1)
        self.assertEqual([r[k] for k in ("4", "8", "10", "11", "12", "a5p", "a6p", "a7p", "a9", "13", "14", "15", "16", "19", "20", "24", "31", "34")],
                         [201000, 2000, 196000, 6000, 190000, 20, 40, 30, 3, 30, 57000, 4000, 61000, 60000, 3540, 3050, 50, 53])

    def test_other_cases(self):
        r = run(s.compute, apportionment="sales_only", line_1=10000, line_a6a=10, line_a7a=3, line_a7b=1)
        self.assertEqual([r[k] for k in ("13", "14", "a9")], [D("33.3333"), 3333, 1])
        r = run(s.compute, line_1=-500, line_27=100, line_36=10, line_38=7)
        self.assertEqual([r[k] for k in ("13", "16", "20", "24", "35", "37", "39")], [100, -500, 0, 50, 50, 40, 47])

    def test_refusals(self):
        for values, words in (({"special_industry": True}, "special industry"), ({"apportionment": "x"}, "three_factor"), ({"line_a7a": 5}, "clear them"),
                              ({"apportionment": "three_factor"}, "everywhere"), ({"apportionment": "sales_only", "line_a7b": 5}, "cannot be more"),
                              ({"line_b1a": 5, "line_b1d": 6}, "between zero"), ({"line_1": 100, "line_17": 81}, "80 percent"), ({"line_18": 50001}, "50,000"),
                              ({"line_21": 1}, "line 20"), ({"line_32": 11}, "20 percent"), ({"line_36": 1}, "line 35")):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(s.compute, **values)


if __name__ == "__main__":
    unittest.main()
