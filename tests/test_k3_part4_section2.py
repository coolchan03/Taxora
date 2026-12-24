"""K-3 Part IV Section 2 lines 9-12 and column (d) (taxora/k3_part4_section2.py). Synthetic values,
hand-checked against f1065sk3--2025.pdf page 10 and the 2025 K-2/K-3 instructions (Section 2 text)."""
import unittest
from decimal import Decimal as D

from taxora.k3_part4_section2 import part4_section2

Z = {"a": "0", "b": "0", "c": "0"}
Z12 = {"d": "0"}


def lines(**overrides):
    base = {"9": dict(Z), "10": dict(Z), "11": dict(Z), "12": dict(Z12)}
    base.update(overrides)
    return base


class Part4Section2Tests(unittest.TestCase):
    def test_hand_case_column_d_is_a_plus_b_plus_c(self):
        # Line 9: 1,000 + 200 + 300 = 1,500. Line 10: 400 + 0 + 50 = 450.
        # Line 11: 100 + 20 + 30 = 150. Line 12 has only column (d) on the printed form: 5.00.
        r = part4_section2(lines=lines(
            **{"9": {"a": "1000.00", "b": "200.00", "c": "300.00"},
               "10": {"a": "400.00", "b": "0", "c": "50.00"},
               "11": {"a": "100.00", "b": "20.00", "c": "30.00"},
               "12": {"d": "5.00"}}),
            reviewed=True)
        self.assertEqual(r["9"]["d"], D("1500.00"))
        self.assertEqual(r["10"]["d"], D("450.00"))
        self.assertEqual(r["11"]["d"], D("150.00"))
        self.assertEqual(r["12"], {"d": D("5.00")})
        self.assertEqual(r["9"]["b"], D("200.00"))

    def test_line_12_refuses_a_column_split(self):
        with self.assertRaisesRegex(ValueError, "line 12: enter column \\(d\\) only"):
            part4_section2(lines=lines(**{"12": {"a": "0", "b": "0", "c": "5.00"}}), reviewed=True)

    def test_zero_entries_are_explicit(self):
        r = part4_section2(lines=lines(), reviewed=True)
        self.assertTrue(all(r[k]["d"] == D("0.00") for k in ("9", "10", "11", "12")))

    def test_refuses_unreviewed(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            part4_section2(lines=lines(), reviewed=False)

    def test_refuses_missing_line(self):
        partial = lines()
        del partial["12"]
        with self.assertRaisesRegex(ValueError, "needs lines 9, 10, 11 and 12"):
            part4_section2(lines=partial, reviewed=True)

    def test_refuses_section_1_or_3_lines(self):
        with self.assertRaisesRegex(ValueError, "not 1-8 or 13-16"):
            part4_section2(lines={"1": dict(Z), "9": dict(Z), "10": dict(Z), "11": dict(Z)},
                           reviewed=True)

    def test_refuses_missing_cell(self):
        bad = lines(**{"9": {"a": "1.00", "b": "2.00"}})
        with self.assertRaisesRegex(ValueError, "enter columns"):
            part4_section2(lines=bad, reviewed=True)

    def test_refuses_blank_cell(self):
        bad = lines(**{"10": {"a": None, "b": "0", "c": "0"}})
        with self.assertRaisesRegex(ValueError, "Missing K-3 Part IV Section 2 entry: line 10"):
            part4_section2(lines=bad, reviewed=True)

    def test_refuses_negative_cell(self):
        bad = lines(**{"11": {"a": "-1.00", "b": "0", "c": "0"}})
        with self.assertRaisesRegex(ValueError, "can't be negative"):
            part4_section2(lines=bad, reviewed=True)

    def test_refuses_non_numeric_cell(self):
        bad = lines(**{"9": {"a": "abc", "b": "0", "c": "0"}})
        with self.assertRaises(Exception):
            part4_section2(lines=bad, reviewed=True)


if __name__ == "__main__":
    unittest.main()
