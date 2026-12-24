"""K-3 Parts IV, IX and X arithmetic (taxora/k3_parts_4_9_10.py). Synthetic values, hand-checked.
Source: f1065sk3--2025.pdf; i1065sk3--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.k3_parts_4_9_10 import P10_COLUMNS, part10, part4_line14, part9_line19

Z = {c: "0" for c in P10_COLUMNS}


class Part4Tests(unittest.TestCase):
    def test_line_14f(self):
        # (a): (1,000,000 + 50,000) - (200,000 + 100,000 + 30,000) = 720,000.
        v = {"14A": "1000000.00", "14B": "50000.00", "14C": "200000.00", "14D": "100000.00",
             "14E": "30000.00"}
        z = {k: "0" for k in v}
        r = part4_line14(columns={"a": v, "b": z}, reviewed=True)
        self.assertEqual(r["a"]["14F"], D("720000.00"))
        self.assertEqual(r["b"]["14F"], D("0.00"))

    def test_refuses_negative_14f(self):
        v = {"14A": "10.00", "14B": "0", "14C": "10.01", "14D": "0", "14E": "0"}
        z = {k: "0" for k in v}
        with self.assertRaisesRegex(ValueError, "14F"):
            part4_line14(columns={"a": v, "b": z}, reviewed=True)


class Part9Tests(unittest.TestCase):
    L = {k: "0" for k in ("7", "8", "9", "10a", "10b", "11", "12", "13", "14a", "14b", "15", "16")}

    def test_line_19(self):
        # 7-16 sum = 1,000 + 500 + 250 = 1,750; less 17 (300) and 18 (50) = 1,400.
        r = part9_line19(lines_7_to_16={**self.L, "9": "1000.00", "11": "500.00", "12": "250.00"},
                         line17="300.00", line18="50.00", reserved={"6": "0", "20": "0"},
                         reviewed=True)
        self.assertEqual((r["sum_7_to_16"], r["19"]), (D("1750.00"), D("1400.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "below zero"):
            part9_line19(lines_7_to_16=self.L, line17="1.00", line18="0", reserved={},
                         reviewed=True)
        with self.assertRaisesRegex(ValueError, "reserved"):
            part9_line19(lines_7_to_16=self.L, line17="0", line18="0", reserved={"20": "1.00"},
                         reviewed=True)
        with self.assertRaisesRegex(ValueError, "needs lines"):
            part9_line19(lines_7_to_16={"7": "0"}, line17="0", line18="0", reserved={},
                         reviewed=True)


def full(rows):
    return {str(i): dict(Z) for i in range(1, rows + 1)}


class Part10Tests(unittest.TestCase):
    def test_hand_case(self):
        g = full(20)
        g["1"] = {**Z, "a": "1000.00", "c": "600.00", "g": "400.00"}
        g["6"] = {**Z, "a": "100.00", "e": "100.00"}
        d = full(23)
        d["1"] = {**Z, "a": "300.00", "c": "300.00"}
        d["16"] = {**Z, "a": "50.00", "g": "50.00"}
        r = part10(gross_income=g, deductions=d, reviewed=True)
        self.assertEqual((r["21"]["a"], r["24"]["a"], r["25"]["a"]),
                         (D("1100.00"), D("350.00"), D("750.00")))
        self.assertEqual((r["25"]["c"], r["25"]["e"], r["25"]["g"]),
                         (D("300.00"), D("100.00"), D("350.00")))

    def test_net_loss_allowed_refusals(self):
        d = full(23)
        d["1"] = {**Z, "a": "10.00"}
        r = part10(gross_income=full(20), deductions=d, reviewed=True)
        self.assertEqual(r["25"]["a"], D("-10.00"))
        g = full(20)
        g["17"] = {**Z, "a": "1.00"}
        with self.assertRaisesRegex(ValueError, "reserved"):
            part10(gross_income=g, deductions=full(23), reviewed=True)
        with self.assertRaisesRegex(ValueError, "columns"):
            part10(gross_income={**full(20), "1": {"a": "0"}}, deductions=full(23), reviewed=True)
        with self.assertRaises(ValueError):
            part10(gross_income=full(20), deductions=full(23), reviewed=False)


if __name__ == "__main__":
    unittest.main()
