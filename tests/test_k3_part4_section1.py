"""K-3 Part IV Section 1 lines 1-8 (taxora/k3_part4_section1.py). Synthetic values, hand-checked against
f1065sk3--2025.pdf page 10 and the 2025 i1065s23 Section 1 text (lines 1-8)."""
import unittest
from decimal import Decimal as D

from taxora.k3_part4_section1 import LINES, part4_section1


def base(**overrides):
    values = {line: "0" for line in LINES}
    values.update(overrides)
    return values


class Part4Section1Tests(unittest.TestCase):
    def test_hand_case_each_line_keeps_its_amount(self):
        # Net loss on line 1 is allowed (signed); DEI receipts 10,000 with COGS 4,000 and deductions 3,000;
        # CFC dividends 100; QBAI 4,500 (the instructions' "amount, if any").
        r = part4_section1(lines=base(**{"1": "-500.00", "2a": "10000.00", "2b": "4000.00",
                                         "2c": "3000.00", "4": "100.00", "8": "4500.00"}),
                           reviewed=True)
        self.assertEqual(r["1"], D("-500.00"))
        self.assertEqual(r["2a"], D("10000.00"))
        self.assertEqual(r["2b"], D("4000.00"))
        self.assertEqual(r["2c"], D("3000.00"))
        self.assertEqual(r["4"], D("100.00"))
        self.assertEqual(r["8"], D("4500.00"))
        self.assertEqual(set(r), set(LINES))

    def test_net_amounts_may_be_losses(self):
        r = part4_section1(lines=base(**{"3a": "-250.00", "3b": "-75.50", "5": "-10", "6": "-1", "7": "-2"}),
                           reviewed=True)
        self.assertEqual(r["3a"], D("-250.00"))
        self.assertEqual(r["3b"], D("-75.50"))
        self.assertEqual(r["5"], D("-10.00"))

    def test_zero_entries_are_explicit(self):
        r = part4_section1(lines=base(), reviewed=True)
        self.assertTrue(all(r[k] == D("0.00") for k in LINES))

    def test_refuses_unreviewed(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            part4_section1(lines=base(), reviewed=False)

    def test_refuses_missing_line(self):
        partial = base()
        del partial["8"]
        with self.assertRaisesRegex(ValueError, "missing 8"):
            part4_section1(lines=partial, reviewed=True)

    def test_refuses_section_2_or_3_line(self):
        with self.assertRaisesRegex(ValueError, "no line 13"):
            part4_section1(lines=base(**{"13": "5"}), reviewed=True)

    def test_refuses_blank_entry(self):
        with self.assertRaisesRegex(ValueError, "Missing K-3 Part IV Section 1 line 2a"):
            part4_section1(lines=base(**{"2a": None}), reviewed=True)

    def test_refuses_negative_gross_or_qbai(self):
        for line in ("2a", "2b", "2c", "4", "8"):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError, "can't be negative"):
                    part4_section1(lines=base(**{line: "-1.00"}), reviewed=True)

    def test_refuses_non_numeric_and_extra_decimals(self):
        with self.assertRaises(ValueError):
            part4_section1(lines=base(**{"2a": "abc"}), reviewed=True)
        with self.assertRaises(ValueError):
            part4_section1(lines=base(**{"2a": "1.005"}), reviewed=True)


if __name__ == "__main__":
    unittest.main()
