"""Schedule M-3 Part II and III rough draft tests (synthetic amounts)."""
import unittest
from decimal import Decimal

from taxora.schedule_m3_part23 import part2_totals, part3_totals, tie_part2


def row(a, b="0", c="0", d=None):
    return {"a": a, "b": b, "c": c, "d": d if d is not None else str(Decimal(a) - Decimal(b) - Decimal(c))}


class Part3Tests(unittest.TestCase):
    def test_line39_sums_lines_1_to_38_per_column(self):
        rows = {"1": row("100.00", "0", "0", "100.00"), "31": row("50.00", "10.00", "0", "40.00")}
        t = part3_totals(rows)
        self.assertEqual(t["a"], Decimal("150.00"))
        self.assertEqual(t["d"], Decimal("140.00"))

    def test_blank_column_refused(self):
        with self.assertRaises(ValueError):
            part3_totals({"1": {"a": "1.00", "b": "0", "c": "0"}})  # column (d) missing


class Part2Tests(unittest.TestCase):
    def test_line27_is_reversed_part3_total_and_line30_ties(self):
        p2rows = {"2": row("100.00", "0", "0", "100.00")}
        p3rows = {"8": row("40.00", "0", "0", "40.00")}
        t = part2_totals(p2rows, p3rows)
        self.assertEqual(t["26"]["a"], Decimal("100.00"))
        self.assertEqual(t["27"]["a"], Decimal("-40.00"))
        self.assertEqual(t["30"]["a"], Decimal("60.00"))
        self.assertEqual(t["30"]["d"], Decimal("60.00"))

    def test_tie_reports_line11_and_page1_mismatch(self):
        t = part2_totals({"2": row("100.00", "0", "0", "100.00")}, {})
        self.assertEqual(tie_part2(t, part1_line11="100.00", form1120_page1_line28="100.00"), [])
        diags = tie_part2(t, part1_line11="90.00", form1120_page1_line28="99.00")
        self.assertEqual(len(diags), 2)

    def test_mixed_group_not_drafted(self):
        with self.assertRaises(ValueError):
            part2_totals({}, {}, mixed_group=True)

    def test_line28_other_items_included(self):
        t = part2_totals({}, {}, line28_rows={"28": row("5.00", "0", "0", "5.00")})
        self.assertEqual(t["30"]["a"], Decimal("5.00"))
