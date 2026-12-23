"""Hand-worked checks of the St. Louis and Kansas City earnings tax returns."""
import unittest
from decimal import Decimal as D

from taxora import state_mo_local as mo
from test_state_mo_schedules import keys as run


class MissouriCityTests(unittest.TestCase):
    def test_e1_nonresident(self):
        # 60,000 x 65/260 = 15,000 off; 45,000 x 1% = 450 - 400 withheld = 50 + 2.50 + .50.
        r = run(mo.compute_st_louis_e1, line_1a=50000, line_1b=10000, line_6=400, line_d2=65, line_10="2.50", line_11="0.50")
        self.assertEqual([r[k] for k in ("2", "d1", "d3", "3", "4", "5", "8", "12", "13")], [60000, 260, 25, 15000, 45000, 450, 50, 53, 0])

    def test_e1_resident_credit_and_small_refund(self):
        r = run(mo.compute_st_louis_e1, line_1a=40000, line_6=350, line_7=100)
        self.assertEqual((r["5"], r["8"], r["13"]), (400, 0, 50))
        self.assertEqual(run(mo.compute_st_louis_e1, line_1a=40000, line_6="400.99")["13"], 0)

    def test_e1r(self):
        # 52,000 x 130/260 = 26,000 taxable, 260 tax, 520 withheld.
        r = run(mo.compute_st_louis_e1r, line_1a=52000, line_6=520, line_d1=260, line_d2=130)
        self.assertEqual((r["3"], r["5"], r["7"]), (26000, 260, 260))

    def test_e234(self):
        # Profit 200,000 - 50,000 + 1,000 - 51,000 = 100,000. Shares 50% and 25% of two factors = 37.5% = 37,500, tax 375.
        # Payroll tax 300 x 20% = 60; 25% of 375 = 94; credit 60.
        r = run(mo.compute_st_louis_e234, line_1=200000, line_2=50000, line_4=1000, line_a8=31000, line_a12=20000, line_b1a=1000, line_b1b=500,
                line_b2a=400, line_b2b=100, line_c2=300, line_13=100, allocates_income=True)
        self.assertEqual([r[k] for k in ("7", "8a", "8b", "10", "c3", "c4", "11", "12", "17", "18")],
                         [100000, D("37.5"), 37500, 375, 60, 94, 60, 315, 215, 0])
        r = run(mo.compute_st_louis_e234, line_1=90, line_13=5)
        self.assertEqual((r["10"], r["18"]), (0, 5))
        self.assertEqual(run(mo.compute_st_louis_e234, line_1=1000, line_a13=3000)["9"], 0)
        self.assertEqual(run(mo.compute_st_louis_e234, line_1=9000, line_b4=7000)["10"], 70)

    def test_kansas_city(self):
        r = run(mo.compute_kansas_city_rd109, line_2=80000, line_3=20000, line_6=50, line_7=500)
        self.assertEqual((r["4"], r["5"], r["9"], r["10"]), (60000, 600, 50, 0))

    def test_refusals(self):
        for f, kw, words in (
            (mo.compute_st_louis_e1, {"line_1a": 1000, "line_d2": 261}, "work days"),
            (mo.compute_st_louis_e1, {"line_1a": 1000, "line_7": 11}, "line 7"),
            (mo.compute_st_louis_e1r, {"line_1a": 1000, "line_6": 1}, "Form E-1"),
            (mo.compute_st_louis_e234, {"allocates_income": True, "st_louis_resident_business": True}, "resident business"),
            (mo.compute_st_louis_e234, {"allocates_income": True}, "allocation percent"),
            (mo.compute_st_louis_e234, {"allocates_income": True, "line_b1a": 1, "line_b1b": 2}, "property"),
            (mo.compute_kansas_city_rd109, {"line_2": 1, "line_3": 2}, "line 3"),
        ):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                run(f, **kw)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            mo.compute_st_louis_e1(reviewed=False)


if __name__ == "__main__":
    unittest.main()
