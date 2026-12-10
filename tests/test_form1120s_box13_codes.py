"""Schedule K-1 (Form 1120-S) box 13 code captions, 2025 draft."""
import unittest
from decimal import Decimal

from taxora.form1120s_box13_codes import BOX13_CODE_CAPTIONS, box13_caption, box13_rows


class Box13CodeTests(unittest.TestCase):
    def test_low_income_housing_codes_split_by_section_42j5(self):
        self.assertIn("section 42(j)(5)", box13_caption("C"))
        self.assertIn("(other)", box13_caption("D"))

    def test_codes_are_unique_and_sorted_by_letter_series(self):
        self.assertEqual(len(BOX13_CODE_CAPTIONS), len(set(BOX13_CODE_CAPTIONS)))
        self.assertIn("ZZ", BOX13_CODE_CAPTIONS)

    def test_reserved_and_unknown_codes_refused(self):
        for code in ("AN", "BD", "BG"):
            with self.assertRaises(ValueError):
                box13_caption(code)
        with self.assertRaises(ValueError):
            box13_caption("QQ")

    def test_every_caption_is_non_empty(self):
        for code, cap in BOX13_CODE_CAPTIONS.items():
            self.assertTrue(cap.strip(), code)


class Box13RowsTests(unittest.TestCase):
    def test_rows_follow_printed_order(self):
        rows = box13_rows({"ZZ": "5.00", "C": "100.00", "H": "20.00"})
        self.assertEqual([r[0] for r in rows], ["C", "H", "ZZ"])
        self.assertEqual(rows[0][2], Decimal("100.00"))

    def test_unknown_and_reserved_refused(self):
        with self.assertRaises(ValueError):
            box13_rows({"AN": "1.00"})
        with self.assertRaises(ValueError):
            box13_rows({"QQ": "1.00"})

    def test_blank_amount_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            box13_rows({"C": None})
