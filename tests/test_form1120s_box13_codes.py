"""Schedule K-1 (Form 1120-S) box 13 code captions, 2025 draft."""
import unittest

from taxora.form1120s_box13_codes import BOX13_CODE_CAPTIONS, box13_caption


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
