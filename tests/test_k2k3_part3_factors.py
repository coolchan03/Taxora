"""Schedule K-3 (Form 1065) 2025 Part III Sections 2 and 3 arithmetic (taxora/k2k3_part3_factors.py).
Synthetic values, checked by hand. Source: f1065sk3--2025.pdf Part III Sections 2 and 3."""
import unittest
from decimal import Decimal as D

from taxora.k2k3_part3_factors import section2, section3

Z = {k: "0" for k in ("1", "2", "3", "4", "5", "6b", "6c", "6d", "7", "8")}


def s2(**cols):
    columns = {c: dict(Z) for c in "abcdef"}
    for c, vals in cols.items():
        columns[c].update(vals)
    return columns


class Part3Section2Tests(unittest.TestCase):
    def test_line_6a_is_1_plus_2_minus_3_4_5(self):
        # Column (a): 1 = 1,000, 2 = 200, 3 = 300, 4 = 100, 5 = 50 -> 6a = 750.
        r = section2(columns=s2(a={"1": "1000.00", "2": "200.00", "3": "300.00", "4": "100.00",
                                   "5": "50.00", "6b": "400.00"}), reviewed=True)
        self.assertEqual(r["columns"]["a"]["6a"], D("750.00"))
        self.assertEqual(r["columns"]["g"]["6a"], D("750.00"))
        self.assertEqual(r["total"]["6a"], D("750.00"))

    def test_totals_add_across_columns(self):
        r = section2(columns=s2(a={"1": "1000.00"}, b={"1": "500.00"}), reviewed=True)
        self.assertEqual(r["total"]["1"], D("1500.00"))
        self.assertEqual(r["columns"]["g"]["1"], D("1500.00"))
        self.assertEqual(r["total"]["6a"], D("1500.00"))

    def test_refuses_wrong_column_set(self):
        cols = s2()
        del cols["f"]
        with self.assertRaisesRegex(ValueError, "columns"):
            section2(columns=cols, reviewed=True)

    def test_refuses_6b_above_6a(self):
        with self.assertRaisesRegex(ValueError, "6b"):
            section2(columns=s2(a={"1": "100.00", "6b": "101.00"}), reviewed=True)

    def test_refuses_negative_6a(self):
        with self.assertRaisesRegex(ValueError, "6a"):
            section2(columns=s2(a={"3": "10.00"}), reviewed=True)

    def test_refuses_missing_entry(self):
        cols = s2()
        del cols["a"]["7"]
        with self.assertRaisesRegex(ValueError, "7"):
            section2(columns=cols, reviewed=True)

    def test_refuses_unreviewed(self):
        with self.assertRaises(ValueError):
            section2(columns=s2(), reviewed=False)


class Part3Section3Tests(unittest.TestCase):
    def test_section3_totals(self):
        cols = {c: {"1": "0", "2": "0", "3": "0", "4": "0"} for c in "abcde"}
        cols["a"]["1"] = "1000.00"
        cols["c"]["1"] = "250.00"
        r = section3(columns=cols, reviewed=True)
        self.assertEqual(r["total"]["1"], D("1250.00"))
        self.assertEqual(r["columns"]["f"]["1"], D("1250.00"))

    def test_refuses_wrong_column_set(self):
        cols = {c: {"1": "0", "2": "0", "3": "0", "4": "0"} for c in "abcd"}
        with self.assertRaisesRegex(ValueError, "columns"):
            section3(columns=cols, reviewed=True)

    def test_refuses_negative(self):
        cols = {c: {"1": "0", "2": "0", "3": "0", "4": "0"} for c in "abcde"}
        cols["b"]["2"] = "-1.00"
        with self.assertRaises(ValueError):
            section3(columns=cols, reviewed=True)


if __name__ == "__main__":
    unittest.main()
