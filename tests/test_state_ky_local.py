"""Hand-worked checks of the Kentucky standard occupational license fee return."""
import unittest
from decimal import Decimal as D

from taxora.state_ky_local import compute_ol_d
from test_state_mo_schedules import keys

BASE = {"entity": "Individual resident", "fee_rate_percent": "2", "rate_source": "synthetic district sheet"}


def run(**kw):
    return keys(compute_ol_d, **{**BASE, **kw})


class KentuckyOccupationalTests(unittest.TestCase):
    def test_net_profit_with_apportionment(self):
        # Profit 80,000 + 1,000 tax added back = 81,000. Sales 50%, payroll 25% -> 37.5% = 30,375 x 2% = 607.50 -> 608.
        r = run(line_n2=80000, line_n9=1000, line_s1a=50000, line_s1b=100000, line_s2a=5000, line_s2b=20000, all_business_in_district=False, line_12=700,
                line_18a=50)
        self.assertEqual([r[k] for k in ("n17", "s1c", "s2c", "s3", "2", "3", "4", "13", "17", "18a", "18b")],
                         [81000, 50, 25, 75, D("37.5"), 30375, 608, -92, -92, 50, 42])

    def test_minimum_maximum_and_loss(self):
        self.assertEqual(run(line_n2=-5000, line_5=25)["17"], 25)
        self.assertEqual(run(line_n2=1000000, line_6=5000)["17"], 5000)
        self.assertEqual(run(line_n2=10000, line_8=300)["9"], 0)

    def test_gross_receipts_and_alcohol(self):
        r = run(line_g2=100000, line_g12=6000, line_g13=4000, fee_rate_percent="0.1")
        self.assertEqual((r["g15"], r["4"]), (90000, 90))
        # Net profit 40,000 with 25% alcoholic sales: 10,000 comes off.
        r = run(line_n2=40000, line_a1=25000, line_a2=100000)
        self.assertEqual((r["a3"], r["n14"], r["n17"]), (25, 10000, 30000))
        self.assertEqual(run(line_n2=-40000, line_a1=25000, line_a2=100000)["n14"], 0)

    def test_schedule_w(self):
        # 52,000 - 2,000 = 50,000 x 130/260 = 25,000 x 2% = 500.
        r = run(line_w1=52000, line_w2=2000, line_w3a=130, line_w3b=260)
        self.assertEqual((r["w4"], r["w5"], r["10"], r["17"]), (50, 25000, 500, 500))

    def test_refusals(self):
        for kw, words in (
            ({"entity": "Trust"}, "entity"), ({"fee_rate_percent": "x"}, "percent"), ({"rate_source": ""}, "source"),
            ({"line_n2": 1, "line_g2": 1}, "not both"), ({"entity": "Corporation", "line_w1": 1}, "Schedule W"),
            ({"line_s1a": 2, "line_s1b": 1, "all_business_in_district": False}, "receipts"),
            ({"all_business_in_district": False}, "apportionment"), ({"line_5": 10, "line_6": 5}, "maximum"), ({"line_18a": 1}, "overpayment"),
        ):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                run(**kw)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            compute_ol_d(reviewed=False, **BASE)


if __name__ == "__main__":
    unittest.main()
