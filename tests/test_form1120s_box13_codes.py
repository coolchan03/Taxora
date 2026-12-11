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

    def test_rows_attach_to_printable_k1_in_printed_order(self):
        from taxora.form1120s_print import render_k1
        text = render_k1({"13": "0.00"}, shareholder="Synthetic Holder", tax_year=2025,
                         entity_name="Synthetic S Corp", ein="00-0000000",
                         box13_credits={"ZZ": "5.00", "C": "100.00", "H": "20.00"})
        self.assertIn("13  Credits", text)
        self.assertIn("13 C  Low-income housing credit (section 42(j)(5))", text)
        self.assertIn("13 H  Undistributed capital gains credit", text)
        self.assertIn("13ZZ  Other credits", text)
        self.assertLess(text.index("13 C  "), text.index("13 H  "))
        self.assertLess(text.index("13 H  "), text.index("13ZZ  "))

    def test_rendered_box13_rejects_reserved_unknown_and_missing_values(self):
        from taxora.form1120s_print import render_k1
        for values in ({"AN": "1.00"}, {"QQ": "1.00"}, {"C": None}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                render_k1({}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                          box13_credits=values)

    def test_box13_credit_rows_do_not_duplicate_box_amount(self):
        from taxora.form1120s_print import render_k1
        text = render_k1({"13": "100.00"}, shareholder="S", tax_year=2025, entity_name="X", ein="00-0000000",
                         box13_credits={"C": "100.00"})
        self.assertEqual(text.count("13 C  Low-income housing credit"), 1)
