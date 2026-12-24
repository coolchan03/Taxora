"""Hand-worked checks of the Denver occupational privilege tax."""
import unittest
from decimal import Decimal as D

from taxora.state_co_denver import compute
from test_state_mo_schedules import keys as run


class DenverTests(unittest.TestCase):
    def test_year(self):
        # Two employees all year: 24 x 5.75 = 138; one owner all year: (24 + 12) x 4 = 144.
        r = run(compute, line_1=24, line_2=12, line_6=100)
        self.assertEqual([r[k] for k in "3457"], [138, 144, 282, 182])
        self.assertEqual(run(compute, line_1=1)["5"], D("9.75"))

    def test_refusals(self):
        for values, words in (({"line_1": "1.5"}, "whole months"), ({"line_2": 1, "line_6": 5}, "refund")):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(compute, **values)


if __name__ == "__main__":
    unittest.main()
