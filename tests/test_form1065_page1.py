import unittest
from decimal import Decimal

from taxora import form1065_page1 as p


def full(**over):
    v = {k: "0.00" for k in p.INPUT_LINES}
    v.update({"1a": "1000.00", "1b": "100.00", "2": "300.00"})
    v.update(over)
    return v


class CaptionTests(unittest.TestCase):
    def test_keys_printed_and_unique(self):
        keys = [k for k, _ in p.PAGE1_LINES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(keys, ["1a", "1b", "1c", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13",
                                "14", "15", "16a", "16b", "16c", "17", "18", "19", "20", "21", "22", "23"])

    def test_inputs_and_computed_cover_page1(self):
        self.assertEqual(set(p.INPUT_LINES) | set(p.COMPUTED_LINES), {k for k, _ in p.PAGE1_LINES})

    def test_16c_caption_is_marked_unverified(self):
        self.assertIn("not verified", dict(p.PAGE1_LINES)["16c"])


class ArithmeticTests(unittest.TestCase):
    def test_full_chain(self):
        lines, incomplete = p.compute_page1(full(**{"4": "10.00", "6": "5.00", "9": "20.00", "16a": "50.00",
                                                    "16b": "10.00", "21": "7.00"}))
        self.assertEqual(incomplete, [])
        self.assertEqual(lines["1c"], Decimal("900.00"))
        self.assertEqual(lines["3"], Decimal("600.00"))
        self.assertEqual(lines["8"], Decimal("615.00"))
        self.assertEqual(lines["16c"], Decimal("40.00"))
        self.assertEqual(lines["22"], Decimal("67.00"))
        self.assertEqual(lines["23"], Decimal("548.00"))

    def test_lines_4_to_7_flow_into_line_8(self):
        lines, _ = p.compute_page1(full(**{"4": "1.00", "5": "2.00", "6": "3.00", "7": "4.00"}))
        self.assertEqual(lines["8"], Decimal("610.00"))

    def test_line_16c_flows_into_line_22(self):
        lines, _ = p.compute_page1(full(**{"16a": "100.00", "16b": "40.00"}))
        self.assertEqual(lines["16c"], Decimal("60.00"))
        self.assertEqual(lines["22"], Decimal("60.00"))


class MissingInputTests(unittest.TestCase):
    def test_blank_named_and_dependent_totals_none(self):
        v = full()
        v["9"] = None
        lines, incomplete = p.compute_page1(v)
        self.assertIn("9", incomplete)
        self.assertIsNone(lines["22"])
        self.assertIsNone(lines["23"])
        self.assertEqual(lines["8"], Decimal("600.00"))

    def test_blank_never_zero(self):
        v = full()
        v["5"] = None
        lines, _ = p.compute_page1(v)
        self.assertIsNone(lines["8"])

    def test_unknown_line_refused(self):
        with self.assertRaises(p.Form1065Error):
            p.compute_page1(full(**{"24": "1.00"}))


if __name__ == "__main__":
    unittest.main()
