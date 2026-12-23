"""Hand-worked checks of the Pennsylvania local earned income tax return and the local services tax."""
import unittest
from decimal import Decimal as D

from taxora import state_pa_local as pa
from test_state_mo_schedules import keys as run

RATE = {"local_rate_percent": "1.25", "rate_source": "synthetic register entry"}


class PennsylvaniaLocalTests(unittest.TestCase):
    def test_return_two_columns(self):
        # A: 60,000 - 1,000 + 500 = 59,500; profit 3,000 - 5,000 loss = 0; 1.25% = 743.75 -> 744; paid 700 + 20.
        # B: 10,000 at 1.25% = 125; Philadelphia credit 375 is held to 125, withholding 40 comes back.
        r = run(pa.compute_clgs_32_1, line_1a=60000, line_2a=1000, line_3a=500, line_5a=3000, line_6a=5000, line_10a=700, line_11a=20, line_17a=3,
                line_1b=10000, line_12b=375, line_10b=40, line_15b=10, **RATE)
        self.assertEqual([r[k] for k in ("4a", "7a", "8a", "9a", "13a", "16a", "19a", "14a")], [59500, 0, 59500, 744, 720, 24, 27, 0])
        self.assertEqual([r[k] for k in ("9b", "12b", "13b", "14b", "15b", "16b")], [125, 125, 165, 30, 10, 0])

    def test_withholding_worksheet_prints_the_form_example(self):
        # The form's own example: 10,000 wages, 130 withheld, home 1.25%, work 1.30% -> 5.00 not allowed, 125.00 allowed.
        r = run(pa.compute_clgs_32_1_worksheets, line_1a=10000, line_1b=130, line_1d="1.30", line_2a=10000, line_2b=100, line_2d="1.00",
                home_rate_percent="1.25", rate_source="register")
        self.assertEqual([r[k] for k in ("1e", "1f", "1g", "2e", "2g", "g4")], [D("0.05"), D("5.00"), D("125.00"), 0, 100, D("225.00")])

    def test_nonreciprocal_state_prints_the_delaware_example(self):
        r = run(pa.compute_clgs_32_1_worksheets, line_n1=10000, line_n3=317, home_rate_percent="1", rate_source="register", other_state="Delaware")
        self.assertEqual([r[k] for k in ("n2", "n4", "n5")], [100, 307, 10])
        r = run(pa.compute_clgs_32_1_worksheets, line_n1=10000, line_n3=900, home_rate_percent="1", rate_source="register", other_state="Delaware")
        self.assertEqual(r["n5"], 100)

    def test_proration(self):
        r = run(pa.compute_clgs_32_1_worksheets, line_p1=48000, line_p2=5, line_p3=480, home_rate_percent="0")
        self.assertEqual((r["p4"], r["p5"]), (20000, 200))

    def test_local_services_tax(self):
        self.assertEqual(run(pa.compute_local_services_tax, line_1=52, line_2=30000, line_3=13)["5"], 39)
        self.assertEqual(run(pa.compute_local_services_tax, line_1=52, line_2=11999, line_3=13)["6"], 13)
        self.assertEqual(run(pa.compute_local_services_tax, line_1=10, line_2=11999)["5"], 10)
        self.assertEqual(run(pa.compute_local_services_tax, line_1=10, line_2=11999, grants_low_income_exemption=True)["5"], 0)
        self.assertEqual(run(pa.compute_local_services_tax, line_1=52, line_2=12000, exempt_military_or_disabled_veteran=True)["4"], 0)

    def test_philadelphia(self):
        # 40,000 x 3.75% = 1,500 and 40,000 x 3.74% = 1,496.
        r = run(pa.compute_philadelphia_earnings, line_1=40000, line_2=40000, line_5=2000, line_6=500)
        self.assertEqual([r[k] for k in ("3a", "3b", "4", "8")], [1500, 1496, 2996, 496])
        self.assertEqual(run(pa.compute_philadelphia_earnings, line_1=1000, line_2=1000, philadelphia_resident=False)["4"], D("68.70"))
        self.assertEqual(run(pa.compute_philadelphia_earnings, line_1=1000, line_2=1000, approved_for_state_tax_forgiveness=True)["4"], 30)
        r = run(pa.compute_philadelphia_npt, line_1=100000, line_3=1000, line_5=3000)
        self.assertEqual([r[k] for k in ("2", "4", "9", "10")], [3740, 2740, 260, 685])
        self.assertEqual(run(pa.compute_philadelphia_npt, line_1=-5)["4"], 0)
        r = run(pa.compute_philadelphia_school_income, line_1a=6000, line_1b=5000, line_2=1000, line_5=100)
        self.assertEqual((r["4"], r["8"]), (374, 274))
        r = run(pa.compute_philadelphia_birt, line_1=500000, line_3=100000, line_4=20000, line_7a=73)
        self.assertEqual([r[k] for k in ("2", "6", "7", "10")], [705, 4568, 5200, 5200])
        with self.assertRaisesRegex(ValueError, "carryforward"):
            run(pa.compute_philadelphia_birt, line_3=5, line_4=6)

    def test_refusals(self):
        w = {"home_rate_percent": "1", "rate_source": "register"}
        for f, kw, words in (
            (pa.compute_clgs_32_1, {"local_rate_percent": "1.25"}, "source"),
            (pa.compute_clgs_32_1, {"local_rate_percent": "one", "rate_source": "x"}, "percent"),
            (pa.compute_clgs_32_1, {"local_rate_percent": "7", "rate_source": "x"}, "0 to 5"),
            (pa.compute_clgs_32_1, {"line_15a": 1, **RATE}, "line 15"),
            (pa.compute_clgs_32_1_worksheets, {"line_n1": 1, "other_state": "new jersey", **w}, "reciprocal"),
            (pa.compute_clgs_32_1_worksheets, {"line_p2": 13, **w}, "12"),
            (pa.compute_local_services_tax, {"line_1": 53}, "52"),
        ):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                run(f, **kw)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            pa.compute_local_services_tax(reviewed=False)


if __name__ == "__main__":
    unittest.main()
