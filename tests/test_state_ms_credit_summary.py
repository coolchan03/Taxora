import unittest
from decimal import Decimal as D

from taxora.state_ms_credit_summary import compute_84_401


class Ms401Tests(unittest.TestCase):
    def test_totals_and_carryover(self):
        r = compute_84_401([
            {"code": 19, "earned": "1000", "carryover": "500", "used": "700"},                  # franchise: G = 800
            {"code": 60, "received": "300", "used": "300"},                                      # franchise: G = 0
            {"code": 5, "earned": "2000", "carryover": "1000", "used": "1500", "expired": "200"},  # income: G = 1,300
            {"code": 23, "earned": "400", "used": "0"},                                          # income: G = 400
        ], reviewed=True)
        self.assertEqual((r["line1"], r["line2"]), (D("1000.00"), D("800.00")))
        self.assertEqual((r["line3"], r["line4"]), (D("1500.00"), D("1700.00")))

    def test_no_carryover_codes(self):
        ok = compute_84_401([{"code": 41, "earned": "500", "used": "300", "expired": "200"}], reviewed=True)
        self.assertEqual((ok["line3"], ok["line4"]), (D("300.00"), D("0.00")))
        for row in ({"code": 41, "earned": "500", "used": "300"}, {"code": 44, "carryover": "10"}):
            with self.assertRaises(ValueError):
                compute_84_401([row], reviewed=True)

    def test_refusals(self):
        bad = ([{"code": 99}], [{"code": 5, "earned": "100", "used": "200"}], [{"code": 5, "earned": "-1"}],
               [{"code": 5, "earned": "100", "used": "80", "expired": "30"}],
               [{"code": 5}, {"code": 5}], [{"code": c, "earned": "1"} for c in (5, 6, 7, 8)])
        for rows in bad:
            with self.assertRaises(ValueError, msg=str(rows)):
                compute_84_401(rows, reviewed=True)
        with self.assertRaises(ValueError):
            compute_84_401([], reviewed=False)


if __name__ == "__main__":
    unittest.main()
