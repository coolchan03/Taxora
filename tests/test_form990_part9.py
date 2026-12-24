"""Form 990 (2025) Part IX (taxora/form990_part9.py). Synthetic values, checked by hand.
Source: f990--2025.pdf Part IX and Part I lines 13-17."""
import unittest
from decimal import Decimal as D

from taxora.form990_part9 import LINES, part9


def line(**kw):
    c = {k: "0" for k in LINES}
    c.update(kw)
    return c


class Part9Tests(unittest.TestCase):
    def test_hand_case_totals_and_part_i_lines(self):
        # Grants: 1 = 50,000; 3 = 5,000 -> 13 = 55,000. 4 = 2,000 -> 14.
        # 5 = 80,000, 7 = 40,000, 10 = 9,000 -> 15 = 129,000. 11e = 6,000 -> 16a.
        # 11b = 3,000; 13 = 4,000; 16 = 12,000; 24e = 1,000 -> 17 = 20,000.
        # 25 = 55,000 + 2,000 + 129,000 + 6,000 + 20,000 = 212,000.
        a = line(**{"1": "50000.00", "3": "5000.00", "4": "2000.00", "5": "80000.00",
                    "7": "40000.00", "10": "9000.00", "11e": "6000.00", "11b": "3000.00",
                    "13": "4000.00", "16": "12000.00", "24e": "1000.00"})
        r = part9(column_a=a, reviewed=True)
        self.assertEqual(r["25"]["A"], D("212000.00"))
        self.assertEqual(r["part1_lines_13_to_17"],
                         {"13": D("55000.00"), "14": D("2000.00"), "15": D("129000.00"),
                          "16a": D("6000.00"), "17": D("20000.00")})
        self.assertIsNone(r["part1_line_16b"])

    def test_split_columns_tie_and_feed_line_16b(self):
        a = line(**{"5": "100.00", "11e": "40.00"})
        b = line(**{"5": "60.00"})
        c = line(**{"5": "40.00"})
        d = line(**{"11e": "40.00"})
        r = part9(column_a=a, split={"B": b, "C": c, "D": d}, reviewed=True)
        self.assertEqual(r["25"], {"A": D("140.00"), "B": D("60.00"), "C": D("40.00"),
                                   "D": D("40.00")})
        self.assertEqual(r["part1_line_16b"], D("40.00"))

    def test_refuses_a_split_that_does_not_tie(self):
        a = line(**{"5": "100.00"})
        with self.assertRaisesRegex(ValueError, "line 5"):
            part9(column_a=a, split={"B": line(**{"5": "60.00"}), "C": line(**{"5": "39.99"}),
                                     "D": line()}, reviewed=True)

    def test_schedule_o_flags_over_ten_percent(self):
        # 11g = 3,000 of 20,000 is over 10%; 24e = 2,000 is exactly 10%, not over.
        a = line(**{"1": "15000.00", "11g": "3000.00", "24e": "2000.00"})
        r = part9(column_a=a, reviewed=True)
        self.assertEqual(r["schedule_o_required"], {"11g": True, "24e": False})

    def test_refuses_missing_negative_unknown_unreviewed(self):
        a = line()
        del a["12"]
        with self.assertRaisesRegex(ValueError, "line 12"):
            part9(column_a=a, reviewed=True)
        with self.assertRaises(ValueError):
            part9(column_a=line(**{"1": "-1.00"}), reviewed=True)
        with self.assertRaisesRegex(ValueError, "no line"):
            part9(column_a={**line(), "99": "1.00"}, reviewed=True)
        with self.assertRaises(ValueError):
            part9(column_a=line(), reviewed=False)
        with self.assertRaisesRegex(ValueError, "columns"):
            part9(column_a=line(), split={"B": line()}, reviewed=True)


if __name__ == "__main__":
    unittest.main()
