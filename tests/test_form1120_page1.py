import unittest
from decimal import Decimal

from taxora import form1120_page1 as p
from taxora.form1120_print import PAGE1_LINES


def full(**over):
    v = {k: "0.00" for k in p.INPUT_LINES}
    v.update({"1a": "1000.00", "1b": "100.00", "2": "300.00"})
    v.update(over)
    return v


class CoverageTests(unittest.TestCase):
    def test_every_page1_line_1a_to_30_is_an_input_or_computed(self):
        keys = {k for k, _ in PAGE1_LINES if k not in ("31", "32", "33", "34", "35", "36", "37a", "37b")}
        self.assertEqual(keys, set(p.INPUT_LINES) | set(p.COMPUTED_LINES))

    def test_income_and_deduction_lines_match_printed_sums(self):
        self.assertEqual(p.INCOME_ADDED_TO_11, ("4", "5", "6", "7", "8", "9", "10"))
        self.assertEqual(len(p.DEDUCTIONS_IN_27), 15)


class ArithmeticTests(unittest.TestCase):
    def test_full_chain(self):
        lines, incomplete = p.compute_page1(full(**{"4": "10.00", "6": "5.00", "12": "20.00", "26": "7.00",
                                                    "29a": "3.00", "29b": "2.00"}))
        self.assertEqual(incomplete, [])
        self.assertEqual(lines["1c"], Decimal("900.00"))
        self.assertEqual(lines["3"], Decimal("600.00"))
        self.assertEqual(lines["11"], Decimal("615.00"))
        self.assertEqual(lines["27"], Decimal("27.00"))
        self.assertEqual(lines["28"], Decimal("588.00"))
        self.assertEqual(lines["29c"], Decimal("5.00"))
        self.assertEqual(lines["30"], Decimal("583.00"))

    def test_line_6_through_9_flow_into_line_11(self):
        lines, _ = p.compute_page1(full(**{"6": "1.00", "7": "2.00", "8": "3.00", "9": "4.00"}))
        self.assertEqual(lines["11"], Decimal("610.00"))

    def test_deductions_14_to_25_flow_into_line_27(self):
        lines, _ = p.compute_page1(full(**{"14": "1.00", "15": "2.00", "18": "3.00", "19": "4.00",
                                           "21": "5.00", "23": "6.00", "24": "7.00", "25": "8.00"}))
        self.assertEqual(lines["27"], Decimal("36.00"))


class MissingInputTests(unittest.TestCase):
    def test_blank_line_is_named_and_dependent_totals_are_none(self):
        v = full()
        v["12"] = None
        lines, incomplete = p.compute_page1(v)
        self.assertIn("12", incomplete)
        self.assertIsNone(lines["27"])
        self.assertIsNone(lines["28"])
        self.assertIsNone(lines["30"])
        self.assertEqual(lines["1c"], Decimal("900.00"))

    def test_blank_is_never_treated_as_zero(self):
        v = full()
        v["4"] = None
        lines, _ = p.compute_page1(v)
        self.assertIsNone(lines["11"])

    def test_unknown_line_refused(self):
        with self.assertRaises(p.Page1Error):
            p.compute_page1(full(**{"31": "1.00"}))


if __name__ == "__main__":
    unittest.main()
