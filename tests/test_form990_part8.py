"""Form 990 (2025) Part VIII (taxora/form990_part8.py). Synthetic values, checked by hand.
Source: f990--2025.pdf Part VIII and Part I lines 8-12."""
import unittest
from decimal import Decimal as D

from taxora.form990_part8 import net_rents, net_sales, part8

LINES = ("1a", "1b", "1c", "1d", "1e", "1f", "2a", "2b", "2c", "2d", "2e", "2f", "3", "4", "5",
         "6d", "7d", "8c", "9c", "10c", "11a", "11b", "11c", "11d")


def col(**kw):
    c = {k: "0" for k in LINES}
    c.update(kw)
    return c


def columns(a=None, b=None, c=None, d=None):
    return {"A": col(**(a or {})), "B": col(**(b or {})), "C": col(**(c or {})),
            "D": col(**(d or {}))}


class Part8Tests(unittest.TestCase):
    def test_hand_case_column_totals_and_part_i_lines(self):
        # 1h = 1a-1f = 100,000 + 20,000 = 120,000; 2g = 60,000 + 5,000 = 65,000;
        # 3 = 4,000; 5 = 1,000; 6d = 10,000; 8c = -2,000 (event loss); 11e = 500.
        # 12 = 120,000 + 65,000 + 4,000 + 0 + 1,000 + 10,000 + 0 - 2,000 + 0 + 0 + 500 = 198,500.
        a = {"1a": "100000.00", "1f": "20000.00", "2a": "60000.00", "2f": "5000.00",
             "3": "4000.00", "5": "1000.00", "6d": "10000.00", "8c": "-2000.00",
             "11a": "500.00"}
        r = part8(columns=columns(a=a, c={"2a": "7000.00"}), line1g="5000.00", reviewed=True)
        self.assertEqual(r["columns"]["A"]["1h"], D("120000.00"))
        self.assertEqual(r["columns"]["A"]["2g"], D("65000.00"))
        self.assertEqual(r["part1_line_12"], D("198500.00"))
        self.assertEqual(r["part1_lines_8_to_11"],
                         {"8": D("120000.00"), "9": D("65000.00"), "10": D("4000.00"),
                          "11": D("9500.00")})
        # Part I line 7a is the unrelated business revenue in column (C).
        self.assertEqual(r["part1_line_7a"], D("7000.00"))

    def test_net_rents_and_sales(self):
        r = net_rents(real_gross="12000.00", real_expenses="4000.00", personal_gross="1000.00",
                      personal_expenses="1500.00")
        self.assertEqual(r["6c_personal"], D("-500.00"))
        self.assertEqual(r["6d"], D("7500.00"))
        s = net_sales(securities_gross="9000.00", securities_basis="6000.00",
                      other_gross="0", other_basis="0")
        self.assertEqual(s["7d"], D("3000.00"))

    def test_net_line_may_be_a_loss_but_others_may_not(self):
        r = part8(columns=columns(a={"7d": "-1000.00", "1a": "3000.00"}), line1g="0",
                  reviewed=True)
        self.assertEqual(r["part1_line_12"], D("2000.00"))
        with self.assertRaises(ValueError):
            part8(columns=columns(a={"3": "-1.00"}), line1g="0", reviewed=True)

    def test_line_1g_cannot_exceed_1h(self):
        with self.assertRaisesRegex(ValueError, "1g"):
            part8(columns=columns(a={"1a": "100.00"}), line1g="100.01", reviewed=True)

    def test_refuses_missing_column_and_missing_line(self):
        cols = columns()
        del cols["D"]
        with self.assertRaisesRegex(ValueError, "columns"):
            part8(columns=cols, line1g="0", reviewed=True)
        cols = columns()
        del cols["A"]["5"]
        with self.assertRaisesRegex(ValueError, "line 5"):
            part8(columns=cols, line1g="0", reviewed=True)

    def test_refuses_unreviewed(self):
        with self.assertRaises(ValueError):
            part8(columns=columns(), line1g="0", reviewed=False)

    def test_ties_into_the_part_i_summary(self):
        from taxora.form990_core import part1_summary
        a = {"1a": "200000.00", "2a": "50000.00", "3": "30000.00", "5": "20000.00"}
        r = part8(columns=columns(a=a), line1g="0", reviewed=True)
        p = r["part1_lines_8_to_11"]
        s = part1_summary(
            part8_line12=str(r["part1_line_12"]),
            part8_lines={k: str(p[k]) for k in ("8", "9", "10", "11")},
            part9_line25="280000.00",
            part9_lines_13_17={"13": "100000.00", "14": "0", "15": "120000.00", "16a": "0",
                               "17": "60000.00"},
            part10_16="5000.00", part10_26="500.00")
        self.assertEqual(s["12"], D("300000.00"))


if __name__ == "__main__":
    unittest.main()
