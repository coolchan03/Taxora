"""Hand-worked checks of the Pennsylvania, Missouri and Oklahoma estate and trust returns."""
import unittest
from decimal import Decimal as D

from taxora import state_mo_fiduciary as mo, state_ok_fiduciary as ok, state_pa_fiduciary as pa
from test_state_mo_schedules import keys as run


class FiduciaryTests(unittest.TestCase):
    def test_pa41(self):
        # Income 1,000 + 9,000 (the 4,000 loss does not count) less 5,000 distributed = 5,000 x 3.07% = 153.50, rounded to 154, plus 30.
        r = run(pa.compute, line_1=1000, line_3=-4000, line_5=9000, line_8=5000, line_11=30, line_13=200, line_19=4, line_21=2, line_25=3)
        self.assertEqual([r[k] for k in ("7", "9", "10", "12", "18", "20", "22", "23", "24")], [10000, 5000, 154, 184, 200, 0, 0, 10, 7])
        r = run(pa.compute, line_1=1000, line_21=2)
        self.assertEqual([r[k] for k in ("20", "22", "23")], [31, 33, 0])

    def test_mo1041(self):
        # Adjustment 1,000 + 600 of bond interest (300 expense is under 500) - 400 = 1,200; estate share 35% = 420.
        # 20,000 + 420 = 20,420; 35% of 2,000 federal tax = 700; 19,720 taxable: 256 + 4.7% x (19,720 - 9,191) = 750.86.
        r = run(mo.compute, line_1=20000, line_t7=2000, line_a1=1500, line_a2=500, line_a4=600, line_a5=300, line_a14=400, line_p5=10000,
                beneficiary_percents="40, 20", charitable_percent="5", line_12=51, line_17=600, line_21=3)
        self.assertEqual([r[k] for k in ("a10", "a18", "a19", "r1a", "r2a", "r5a", "r6a", "r1d", "r6p", "7", "2", "8", "11", "13", "20", "23")],
                         [1600, 400, 1200, 480, 240, 60, 420, 4000, 35, 420, 700, 19720, 751, 700, 100, 103])
        # The instructions' example: line 1 zero, line 8 of 200, exemption 100.
        r = run(mo.compute, line_a9=200, line_9=100)
        self.assertEqual([r[k] for k in ("8", "10", "11")], [200, 100, 0])
        r = run(mo.compute, line_1=130000, line_t7=9000, line_a11=5000)
        self.assertEqual([r[k] for k in ("a20", "5", "2")], [5000, 5000, 450])
        self.assertEqual(run(mo.compute, nonresident=True, line_m10=1313)["11"], 0)

    def test_ok513(self):
        # Oklahoma 6,000 of 12,000 federal = 50%; exemption over 10,000 without the bond interest = 60% of 600 = 360.
        r = run(ok.compute, line_1a=10000, line_2a=2000, line_1b=6000, line_12a=100, line_14a=1000, line_16a=400, line_16b=10, line_21a=600, line_13b=80,
                line_28=200, line_36=5)
        self.assertEqual([r[k] for k in ("11a", "11b", "12b", "14b", "16b", "21b", "22b", "24b")], [12000, 6000, 50, 500, 10, 360, 1000, 5000])
        self.assertEqual(r["35"], 200 - r["25"])
        self.assertEqual([ok.fiduciary_tax(n) for n in (0, 1000, 4000, 10025, 80950, 81000, 100000)], [0, 3, 43, 288, 3658, 3660, D("4563")])

    def test_refusals(self):
        for function, values, words in (
            (pa.compute, {"income_reported_by_grantor": True}, "grantor's PA-40"), (pa.compute, {"line_8": 1}, "line 7"), (pa.compute, {"line_25": 1}, "line 23"),
            (mo.compute, {"beneficiary_percents": "x"}, "as numbers"), (mo.compute, {"beneficiary_percents": "60, 50"}, "100 or less"),
            (mo.compute, {"nonresident": True, "line_1": 1}, "MO-NRF"), (mo.compute, {"line_m10": 1}, "nonresident estate"),
            (mo.compute, {"line_a2": 1}, "line a1"), (mo.compute, {"line_1": 1, "line_9": 1}, "zero line 1"), (mo.compute, {"line_12": 1}, "line 11"),
            (ok.compute, {"nonresident": True}, "513-NR"), (ok.compute, {"special_trust": True}, "own tax computation"),
            (ok.compute, {"line_26": 1}, "line 25"), (ok.compute, {"line_36": 1}, "line 35"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
