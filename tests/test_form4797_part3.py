"""Form 4797 Part III lines 20-32. Synthetic amounts only.

Source: references/federal/irs/2025/f4797--2025.pdf, Part III lines 20-32.
"""
import unittest
from decimal import Decimal

from taxora.form4797_part3 import part3


def _col(**kw):
    base = {"20": "10000", "21": "8000", "22": "3000", "25a": "3000", "26a": "0", "26d": "0",
            "26f": "0", "27b": "0", "28a": "0", "29a": "0"}
    base.update(kw)
    return base


class Form4797Part3Tests(unittest.TestCase):
    def test_section_1245_gain_and_recapture(self):
        out = part3([_col()])
        c = out["columns"][0]
        self.assertEqual(c["23"], Decimal("5000.00"))
        self.assertEqual(c["24"], Decimal("5000.00"))
        self.assertEqual(c["25b"], Decimal("3000.00"))
        self.assertEqual(out["30"], Decimal("5000.00"))
        self.assertEqual(out["31"], Decimal("3000.00"))
        self.assertEqual(out["32"], Decimal("2000.00"))

    def test_section_1250_applicable_percentage_and_excess(self):
        out = part3([_col(**{"26a": "1000", "26b_applicable_percentage": "1",
                             "26d": "500", "25a": "0"})])
        c = out["columns"][0]
        self.assertEqual(c["26g"], Decimal("1500.00"))  # 26b 1000 + 26e 500 (26c 4000 capped by 26d 500)

    def test_line26b_defaults_to_100_percent(self):
        out = part3([_col(**{"26a": "1000", "26d": "0"})])
        self.assertEqual(out["columns"][0]["26g"], Decimal("1000.00"))

    def test_line32_must_not_be_negative_by_construction(self):
        out = part3([_col(**{"25a": "9000"})])
        self.assertEqual(out["columns"][0]["25b"], Decimal("5000.00"))
        self.assertEqual(out["32"], Decimal("0.00"))

    def test_blank_input_refused(self):
        with self.assertRaises(ValueError):
            part3([_col(**{"20": None})])

    def test_column_count_refused(self):
        with self.assertRaises(ValueError):
            part3([])


if __name__ == "__main__":
    unittest.main()
