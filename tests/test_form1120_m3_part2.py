import unittest
from decimal import Decimal

from taxora import form1120_m3_part2 as m


class CaptionTests(unittest.TestCase):
    def test_line_keys_are_printed_and_unique(self):
        keys = [k for k, _ in m.PART2_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        for k in ("1", "17", "22", "23a", "23g", "24", "29a", "29b", "29c", "30"):
            self.assertIn(k, keys)
        self.assertEqual(len(keys), 38)

    def test_printed_captions(self):
        caps = dict(m.PART2_LINES)
        self.assertEqual(caps["17"], "Cost of goods sold (see instructions)")
        self.assertEqual(caps["30"], "Reconciliation totals. Combine lines 29a through 29c")
        self.assertEqual(caps["23e"], "Abandonment losses")

    def test_four_columns_named(self):
        self.assertEqual(len(m.PART2_COLUMNS), 4)


class Line30CheckTests(unittest.TestCase):
    def test_agrees_with_part1_and_form_1120(self):
        v = {"30": ("100.00", "0.00", "0.00", "100.00")}
        self.assertEqual(m.check_line_30(v, part1_line_11="100.00", form1120_line_28="100.00"), [])

    def test_column_a_mismatch_reported(self):
        v = {"30": ("100.00", None, None, None)}
        problems = m.check_line_30(v, part1_line_11="90.00")
        self.assertEqual(len(problems), 1)
        self.assertIn("column (a)", problems[0])

    def test_column_d_mismatch_reported(self):
        v = {"30": (None, None, None, "95.00")}
        problems = m.check_line_30(v, form1120_line_28="100.00")
        self.assertIn("column (d)", problems[0])

    def test_no_check_without_references(self):
        self.assertEqual(m.check_line_30({"30": ("1", "0", "0", "1")}), [])


class RenderPart2Tests(unittest.TestCase):
    def test_renders_values_and_missing(self):
        text = m.render_part2({"1": ("10.00", None, "2.00", "12.00")}, entity_name="Synthetic Corp",
                              ein="00-0000000")
        self.assertIn("Income (loss) from equity method foreign corporations", text)
        self.assertIn("10.00", text)
        self.assertIn("12.00", text)
        self.assertIn("MISSING", text)

    def test_unknown_line_refused(self):
        with self.assertRaises(m.M3Part2Error):
            m.render_part2({"31": ("1", "0", "0", "1")}, entity_name="X", ein="00-0000000")

    def test_wrong_column_count_refused(self):
        with self.assertRaises(m.M3Part2Error):
            m.render_part2({"1": ("1", "0")}, entity_name="X", ein="00-0000000")

    def test_check_line_shown_in_output(self):
        text = m.render_part2({"30": ("100.00", None, None, None)}, entity_name="X", ein="00-0000000",
                              part1_line_11="90.00")
        self.assertIn("CHECK: Line 30 column (a)", text)


if __name__ == "__main__":
    unittest.main()
