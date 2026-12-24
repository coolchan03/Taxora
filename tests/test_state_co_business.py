"""Hand-worked checks of the Colorado business returns."""
import unittest
from decimal import Decimal as D

from taxora import state_co_business as s
from test_state_mo_schedules import keys as run


class ColoradoBusinessTests(unittest.TestCase):
    def test_receipts_factor(self):
        # 250,000 of 1,000,000 = .25; (500,000 - 40,000) x .25 = 115,000 + 10,000.
        r = run(s.compute_receipts_factor, line_1=500000, line_2a=200000, line_2b=900000, line_3a=50000, line_3b=100000, line_d1=40000, line_c1=10000)
        self.assertEqual([r[k] for k in ("8a", "8b", "9", "9p", "11", "12", "14")], [250000, 1000000, D(".25"), 25, 460000, 115000, 125000])

    def test_dr0112(self):
        # 100,000 + 5,000 - 5,000 = 100,000; 20,000 old loss, then min(90,000, 80% of 80,000) = 64,000; 16,000 at 4.4% = 704.
        r = run(s.compute_dr0112, line_1=100000, line_5=5000, line_9=5000, line_x1=20000, line_x2=90000, line_20=100, line_28=500, line_49=5)
        self.assertEqual([r[k] for k in ("14", "16a", "16b", "16c", "16d", "18", "19", "24", "27", "47", "48", "52")],
                         [100000, 20000, 80000, 64000, 84000, 16000, 704, 604, 604, 500, 104, 109])
        # The instruction example for line 32: 18,000 / 25,000 x 2,000 = 1,440.
        r = run(s.compute_dr0112, line_1=50000, line_15=10000, line_v1=25000, line_v2=2000, line_54=1000, apportioning_income=True)
        self.assertEqual([r[k] for k in ("15", "19", "32", "53", "55")], [10000, 440, 1440, 1000, 0])
        self.assertEqual(run(s.compute_dr0112, line_1=5000, line_v1=100, line_v2=9)["32"], 9)
        self.assertEqual(run(s.compute_dr0112, line_1=50000, exempt_under_pl_86_272=True)["19"], 0)
        self.assertEqual(run(s.compute_dr0112, line_1=-5, line_x1=9)["16d"], 0)

    def test_dr0106(self):
        r = run(s.compute_dr0106, line_1=90000, line_2=10000, line_6=5000, line_12=50000, line_14=200, line_25=1500, line_29=100, composite_return=True)
        self.assertEqual([r[k] for k in ("10", "13", "16", "24", "32")], [95000, 2200, 2000, 2000, 600])
        r = run(s.compute_dr0106, line_1=90000, line_17=60000, line_18=30000, line_25=4000, line_34=40, salt_parity_election=True)
        self.assertEqual([r[k] for k in ("19", "20", "21", "33", "35")], [90000, 3960, 3960, 40, 0])

    def test_schedules(self):
        r = run(s.compute_dr0106cr, line_5a=100, line_5b=60, line_5c=40, line_37a=50, line_37b=10, line_4a=9)
        self.assertEqual([r[k] for k in ("38a", "38b", "38c")], [150, 70, 40])
        # 10,000 + 500 addback - 1,000 - 200 = 9,300 at 4.4% = 409.20; guaranteed payments stay out.
        r = run(s.compute_dr0106k, line_1b=10000, line_4b=7000, line_9b=500, line_12b=1000, line_13b=200, tax_paid_by_entity=True)
        self.assertEqual(r["16"], 409)
        self.assertEqual(run(s.compute_dr0106k, line_1a=1000, resident_owner=True, tax_paid_by_entity=True)["16"], 44)
        self.assertNotIn("16", run(s.compute_dr0106k, line_1a=1000))

    def test_refusals(self):
        for function, values, words in (
            (s.compute_receipts_factor, {}, "needs receipts"),
            (s.compute_receipts_factor, {"line_2a": 5}, "line 2 everywhere"),
            (s.compute_receipts_factor, {"line_d1": 5, "treat_all_as_apportionable": True}, "Clear them"),
            (s.compute_dr0112, {"line_15": 5}, "Schedule RF"),
            (s.compute_dr0112, {"line_1": 200000, "line_17": 150001}, "2025 limit"),
            (s.compute_dr0112, {"line_20": 5}, "line 19"),
            (s.compute_dr0112, {"line_36": 125001}, "yearly limit"),
            (s.compute_dr0112, {"line_45": 501}, "one aircraft"),
            (s.compute_dr0112, {"line_v2": 5}, "actual value"),
            (s.compute_dr0112, {"line_54": 5}, "line 53"),
            (s.compute_dr0106, {"composite_return": True, "salt_parity_election": True}, "cannot both"),
            (s.compute_dr0106, {"line_12": 5}, "only for a composite"),
            (s.compute_dr0106, {"line_14": 5, "composite_return": True}, "line 13"),
            (s.compute_dr0106, {"line_17": 5}, "only for the SALT"),
            (s.compute_dr0106, {"line_25": 5, "line_29": 1}, "out of an overpayment"),
            (s.compute_dr0106, {"line_34": 5}, "line 33"),
            (s.compute_dr0106cr, {"line_5b": 5}, "column A"),
            (s.compute_dr0106cr, {"line_29a": 125001}, "yearly limit"),
            (s.compute_dr0106cr, {"line_36a": 501}, "one aircraft"),
        ):
            with self.subTest(words=words, function=function.__name__), self.assertRaisesRegex(ValueError, words):
                run(function, **values)


if __name__ == "__main__":
    unittest.main()
