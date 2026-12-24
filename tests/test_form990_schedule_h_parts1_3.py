"""Schedule H Parts I-III (taxora/form990_schedule_h_parts1_3.py), hand-checked."""
import unittest
from decimal import Decimal as D

from taxora.form990_schedule_h_parts1_3 import PART1_LINES, PART2_LINES, part1_line7, part2, part3_line7


def rows1(**over):
    r = {k: {"c": "0", "d": "0"} for k in PART1_LINES}
    r.update(over)
    return r


class HTests(unittest.TestCase):
    def test_part1(self):
        rows = rows1(**{"7a": {"c": "600000", "d": "100000"}, "7b": {"c": "1000000", "d": "400000"},
                        "7e": {"c": "50000", "d": "0"}})
        lines, totals = part1_line7(rows=rows, total_expense="10000000", reviewed=True)
        self.assertEqual(lines["7a"]["e"], D("500000.00"))
        self.assertEqual(lines["7a"]["f"], D("5.00"))       # 500,000 / 10,000,000
        self.assertEqual(totals["7d"]["e"], D("1100000.00"))  # 500,000 + 600,000
        self.assertEqual(totals["7d"]["f"], D("11.00"))
        self.assertEqual(totals["7k"]["c"], D("1650000.00"))
        self.assertEqual(totals["7k"]["e"], D("1150000.00"))
        self.assertEqual(totals["7j"]["f"], D("0.50"))

    def test_negative_net_floors_at_zero(self):
        rows = rows1(**{"7c": {"c": "100", "d": "300"}})
        lines, totals = part1_line7(rows=rows, total_expense="1000", reviewed=True)
        self.assertEqual((lines["7c"]["e"], lines["7c"]["f"]), (D("0.00"), D("0.00")))

    def test_part2_and_part3(self):
        rows = {k: {"c": "0", "d": "0"} for k in PART2_LINES}
        rows["3"] = {"c": "30000", "d": "5000"}
        lines, totals = part2(rows=rows, total_expense="1000000", reviewed=True)
        self.assertEqual((totals["10"]["e"], totals["10"]["f"]), (D("25000.00"), D("2.50")))
        self.assertEqual(part3_line7(line5_medicare_revenue="900000", line6_allowable_costs="1100000"), D("-200000.00"))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            part1_line7(rows=rows1(), total_expense="0", reviewed=True)
        with self.assertRaises(ValueError):
            part1_line7(rows=rows1(**{"7a": {"c": "-1", "d": "0"}}), total_expense="10", reviewed=True)
        bad = rows1()
        del bad["7h"]
        with self.assertRaisesRegex(ValueError, "7h"):
            part1_line7(rows=bad, total_expense="10", reviewed=True)
        with self.assertRaises(ValueError):
            part1_line7(rows=rows1(), total_expense="10", reviewed=False)


if __name__ == "__main__":
    unittest.main()
