"""K-3 Parts XI-XIII (taxora/k3_parts_11_12_13.py), hand-checked."""
import unittest
from decimal import Decimal as D

from taxora.k3_parts_11_12_13 import part11_line3, part12, part13


def p13(**kw):
    a = dict(outside_ordinary="0", outside_capital="0", line2="0", line3="0", line4="0", line5="0", line7="0",
             foreign_corporation=False, reviewed=True)
    a.update(kw)
    return part13(**a)


class Parts11To13(unittest.TestCase):
    def test_part11(self):
        self.assertEqual(part11_line3(periods=[{"dividends": "0.1250", "dividend_equivalents": "0.0075"},
                                               {"dividends": "1", "dividend_equivalents": "0"}], reviewed=True),
                         (D("0.1325"), D("1")))
        with self.assertRaises(ValueError):
            part11_line3(periods=[{"dividends": "0.12345", "dividend_equivalents": "0"}], reviewed=True)
        with self.assertRaises(ValueError):
            part11_line3(periods=[{"dividends": "-1", "dividend_equivalents": "0"}], reviewed=True)

    def test_part11_schedules(self):
        from taxora.k3_parts_11_12_13 import part11_schedules
        periods = [{"dividends": "0.1250", "dividend_equivalents": "0.0300"}]
        r = part11_schedules(covered=True, units_outstanding=1000, units_held={"A": 600, "B": 400},
                             periods=periods, reviewed=True)
        self.assertEqual(r["k3"]["A"]["2"], 600)
        self.assertEqual(r["k2"]["3"][0]["total"], D("0.1550"))
        with self.assertRaises(ValueError):
            part11_schedules(covered=True, units_outstanding=10, units_held={"A": 11}, periods=periods,
                             reviewed=True)

    def test_part12_line6(self):
        from taxora.k3_parts_11_12_13 import part12_line6
        r = part12(lines={"1": {"gross": "100.00", "rate": "0.30"}, "5a": {"gross": "1000.00", "rate": "0.30"},
                          "5b": {"gross": "200.00", "rate": "0.15"}}, reviewed=True)
        self.assertEqual(part12_line6(r), D("330.00"))   # 300 + 30; line 1 isn't part of line 6

    def test_part12(self):
        r = part12(lines={"1": {"gross": "10000.00", "rate": "0.30"}, "2": {"gross": "333.33", "rate": "0.1"}},
                   reviewed=True)
        self.assertEqual(r, {"1": D("3000.00"), "2": D("33.33")})
        with self.assertRaises(ValueError):
            part12(lines={"1": {"gross": "1", "rate": "1.5"}}, reviewed=True)

    def test_part13_lower_of(self):
        # Outside ordinary gain 50,000 vs ECI ordinary 80,000 -> 50,000; outside capital 200,000 vs 120,000 -> 120,000.
        r = p13(outside_ordinary="50000", line2="80000", outside_capital="200000", line3="120000")
        self.assertEqual((r["ordinary_eci_included"], r["capital_eci_included"]), (D("50000.00"), D("120000.00")))
        # Losses: outside loss 30,000 vs ECI loss 10,000 -> loss of 10,000 (the smaller magnitude).
        r = p13(outside_capital="-30000", line3="-10000")
        self.assertEqual(r["capital_eci_included"], D("-10000.00"))

    def test_part13_refusals(self):
        with self.assertRaisesRegex(ValueError, "opposite signs"):
            p13(outside_ordinary="100", line2="-50")
        with self.assertRaisesRegex(ValueError, "foreign corporation"):
            p13(foreign_corporation=True, line3="100", line4="10")
        with self.assertRaisesRegex(ValueError, "subsets"):
            p13(line3="100", line4="101")
        with self.assertRaises(ValueError):
            p13(reviewed=False)

    def test_only_line7(self):
        self.assertTrue(p13(line7="5000")["only_line7"])
        self.assertFalse(p13(line7="5000", line3="1")["only_line7"])


if __name__ == "__main__":
    unittest.main()
