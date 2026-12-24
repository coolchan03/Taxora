"""Hand-worked checks of the Kansas property tax refund claims and the underpayment schedule."""
import unittest
from decimal import Decimal as D

from taxora import state_ks_homestead as s
from test_state_mo_schedules import keys as run

OWNER = {"full_year_kansas_homeowner": True}


class KansasClaimTests(unittest.TestCase):
    def test_percent_table(self):
        for income, percent in ((0, 100), (6000, 100), (6001, 96), (7000, 96), (15000, 64), (15001, 60), (16001, 55), (21000, 35), (25001, 10), (26000, 10),
                                (26001, 5), (43389, 5), (43390, 0)):
            with self.subTest(income=income):
                self.assertEqual(s.refund_percent(D(income)), percent)

    def test_k40h(self):
        # 8,000 + 500 + half of 9,001 = 13,001: 68 percent of the 700 limit = 476. A quarter is business: 1,200 x 75% = 900.
        r = run(s.compute_k40h, qualification="age", **OWNER, line_4a=8000, line_4b=500, line_6a=9001, line_12=1200, business_percent="25")
        self.assertEqual([r[k] for k in ("4", "6", "10", "12", "13", "14", "15")], [8500, 4501, 13001, 900, 700, 68, 476])
        self.assertEqual(run(s.compute_k40h, qualification="age", **OWNER, line_4a=30000, line_12=80)["15"], 0)

    def test_k40pt_and_svr(self):
        r = run(s.compute_k40pt, age_65_all_year=True, **OWNER, line_4a=1000, line_6a=12000, line_11=1001)
        self.assertEqual([r[k] for k in ("10", "12")], [13000, 751])
        r = run(s.compute_k40svr, qualification="disabled_or_blind", base_year="2022", **OWNER, line_4=20000, line_5=-1000, line_7=2500, line_8b=200000, line_8c=2100)
        self.assertEqual([r[k] for k in ("6", "8a", "9")], [19000, 2022, 400])

    def test_k210(self):
        # 90% of 4,000 = 3,600, last year 3,000: 750 a quarter. Withholding 1,000 leaves 500, 1,000, 1,500, 2,000 short.
        # 500 x 61 x 9% / 365 = 7.52; 1,000 x 92 = 22.68; 1,500 x 107 = 39.58 and 15 days at 8% = 4.93; 2,000 x 90 at 8% = 39.45.
        r = run(s.compute_k210, line_1=4000, line_3=3000, line_4=1000)
        self.assertEqual([r[k] for k in ("2", "5a", "9d", "11a", "11d", "15a", "15b", "15c", "16c", "16d", "18")], [3600, 250, 3000, 500, 2000, 8, 23, 40, 5, 39, 115])
        self.assertEqual(run(s.compute_k210, line_1=1400, line_3=3000, line_4=1000)["18"], 0)
        r = run(s.compute_k210, line_1=4000, line_3=3000, line_4=3000, uses_annualized_income=True, line_t1=100)
        self.assertEqual([r[k] for k in ("10a", "18")], [23, 0])

    def test_refusals(self):
        good = {"qualification": "age", **OWNER}
        for function, values, words in (
            (s.compute_k40h, {}, "own the home"), (s.compute_k40h, {**good, "other_refund_claimed": True}, "only one"),
            (s.compute_k40h, {**good, "died_in_2025": True}, "decedent"), (s.compute_k40h, {**good, "business_percent": "101"}, "0 to 100"),
            (s.compute_k40h, {**good, "line_4a": 43390}, "43,389"), (s.compute_k40pt, {**OWNER}, "qualify by age"),
            (s.compute_k40pt, {**OWNER, "age_65_all_year": True, "line_9": 25381}, "25,380"), (s.compute_k40svr, {**good}, "base year is"),
            (s.compute_k40svr, {**good, "base_year": "2022", "line_8b": 350001}, "350,000"), (s.compute_k40svr, {**good, "base_year": "2022", "line_4": 58042}, "58,041"),
            (s.compute_k210, {"paid_an_installment_late": True}, "by hand"), (s.compute_k210, {"farmer_or_fisher": True, "uses_annualized_income": True}, "10b"),
            (s.compute_k210, {"days_from_january_15": "91"}, "at most 90"), (s.compute_k210, {"line_t1": 5}, "turn on"), (s.compute_k210, {"line_6a": 5}, "running total"),
        ):
            with self.subTest(words=words), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
