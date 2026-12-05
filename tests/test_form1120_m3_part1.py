import unittest
from decimal import Decimal

from taxora import form1120_m3_part1 as m


class CaptionTests(unittest.TestCase):
    def test_printed_captions(self):
        caps = {k: c for k, c in m.AMOUNT_LINES}
        self.assertEqual(caps["11"], "Net income (loss) per income statement of includible corporations. Combine lines 4 through 10")
        self.assertEqual(dict(m.TABLE12_LINES)["12d"], "Included on Part I, line 7")

    def test_all_printed_part1_lines_present_once(self):
        keys = [k for k, _ in m.YES_NO_LINES] + [k for k, _ in m.TEXT_LINES] + [k for k, _ in m.AMOUNT_LINES] + [k for k, _ in m.TABLE12_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        for k in ("1a", "1b", "1c", "2b", "2c", "3a", "4a", "5a", "5b", "6a", "6b", "7a", "7b", "7c", "8", "9",
                  "10a", "10b", "10c", "11", "12a", "12b", "12c", "12d", "2a", "3b", "3c"):
            self.assertIn(k, keys)


class Line11Tests(unittest.TestCase):
    def test_subtracts_5a_6a_and_adds_others(self):
        v = {"4a": "100.00", "5a": "10.00", "5b": "2.00", "6a": "5.00", "6b": "1.00",
             "7a": "3.00", "7b": "4.00", "7c": "5.00", "8": "6.00", "9": "7.00", "10a": "8.00",
             "10b": "9.00", "10c": "10.00"}
        self.assertEqual(m.combine_line_11(v), Decimal("100.00") - Decimal("10.00") + Decimal("2.00")
                         - Decimal("5.00") + Decimal("1.00") + Decimal("3.00") + Decimal("4.00")
                         + Decimal("5.00") + Decimal("6.00") + Decimal("7.00") + Decimal("8.00")
                         + Decimal("9.00") + Decimal("10.00"))

    def test_matching_line_11_is_ok(self):
        ok, computed, printed = m.check_line_11({"4a": "100.00", "5a": "10.00", "11": "90.00"})
        self.assertTrue(ok)
        self.assertEqual(computed, Decimal("90.00"))

    def test_mismatch_is_reported_not_overwritten(self):
        ok, computed, printed = m.check_line_11({"4a": "100.00", "5a": "10.00", "11": "100.00"})
        self.assertFalse(ok)
        self.assertEqual(printed, Decimal("100.00"))
        self.assertEqual(computed, Decimal("90.00"))

    def test_no_check_when_inputs_missing(self):
        ok, _, _ = m.check_line_11({})
        self.assertIsNone(ok)


class RenderPart1Tests(unittest.TestCase):
    def test_renders_captions_values_and_missing(self):
        text = m.render_part1({"1a": True, "4a": "100.00", "12a": ("1000.00", "250.00")},
                              entity_name="Synthetic Corp", ein="00-0000000")
        self.assertIn("Did the corporation file SEC Form 10-K", text)
        self.assertIn("Yes", text)
        self.assertIn("100.00", text)
        self.assertIn("1000.00", text)
        self.assertIn("MISSING", text)

    def test_unknown_line_refused(self):
        with self.assertRaises(m.M3Part1Error):
            m.render_part1({"99": "1"}, entity_name="X", ein="00-0000000")

    def test_yes_no_requires_bool(self):
        with self.assertRaises(m.M3Part1Error):
            m.render_part1({"1a": "yes"}, entity_name="X", ein="00-0000000")

    def test_mismatch_line_flagged_in_output(self):
        text = m.render_part1({"4a": "100.00", "5a": "10.00", "11": "100.00"}, entity_name="X", ein="00-0000000")
        self.assertIn("CHECK: line 11", text)


if __name__ == "__main__":
    unittest.main()
