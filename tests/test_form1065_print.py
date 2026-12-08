"""Printable Form 1065 page 1 and K-1 print model. Synthetic values and synthetic captions only."""
import unittest

from taxora.form1065_print import (
    FIELD_NAME_MAP,
    build_k1_print,
    build_page_print,
    render_text,
)
from taxora.diagnostics import DiagnosticError
from taxora.form1065_chain_print import render_page1
from taxora.form1065_print import Form1065PrintError

ORDER = ("1a", "1c", "2", "3")
CAPTIONS = {
    "1a": "Synthetic gross receipts caption",
    "1c": "Synthetic balance caption",
    "2": "Synthetic second line caption",
    "3": "Synthetic third line caption",
}


class PagePrintTests(unittest.TestCase):
    def test_rows_follow_line_order_and_carry_caption_and_amount(self):
        model = build_page_print(
            "1065-p1", ORDER, {"1a": "100.00", "1c": "90.5", "2": "0", "3": "-4.00"}, CAPTIONS
        )
        self.assertEqual([r.line for r in model.rows], list(ORDER))
        self.assertEqual(model.rows[0].caption, "Synthetic gross receipts caption")
        self.assertEqual(str(model.rows[1].amount), "90.50")
        self.assertEqual(str(model.rows[3].amount), "-4.00")
        self.assertTrue(model.complete)

    def test_missing_caption_is_refused_even_without_value(self):
        captions = dict(CAPTIONS)
        del captions["2"]
        with self.assertRaisesRegex(ValueError, "caption"):
            build_page_print("1065-p1", ORDER, {"1a": "1.00"}, captions)

    def test_blank_caption_is_refused(self):
        captions = dict(CAPTIONS, **{"1a": "   "})
        with self.assertRaisesRegex(ValueError, "caption"):
            build_page_print("1065-p1", ORDER, {"1a": "1.00"}, captions)

    def test_value_for_unknown_line_is_refused(self):
        with self.assertRaisesRegex(ValueError, "unknown line"):
            build_page_print("1065-p1", ORDER, {"99": "1.00"}, CAPTIONS)

    def test_missing_amount_marks_incomplete_and_is_not_zero(self):
        model = build_page_print("1065-p1", ORDER, {"1a": "1.00"}, CAPTIONS)
        self.assertFalse(model.complete)
        row = {r.line: r for r in model.rows}["2"]
        self.assertIsNone(row.amount)
        self.assertIn("MISSING", render_text(model))

    def test_invalid_money_string_is_refused(self):
        with self.assertRaises(ValueError):
            build_page_print("1065-p1", ORDER, {"1a": "1.001"}, CAPTIONS)

    def test_attachments_are_listed_per_line_and_in_set(self):
        model = build_page_print(
            "1065-p1", ORDER, {"1a": "1.00"}, CAPTIONS,
            attachments={"3": ["Synthetic statement A"]},
        )
        self.assertEqual(model.rows[3].attachments, ("Synthetic statement A",))
        self.assertEqual(model.attachments, ("Synthetic statement A",))

    def test_blank_attachment_name_is_refused(self):
        with self.assertRaisesRegex(ValueError, "attachment"):
            build_page_print("1065-p1", ORDER, {"1a": "1.00"}, CAPTIONS, attachments={"1a": [" "]})

    def test_field_id_is_none_while_mapping_is_empty(self):
        self.assertEqual(FIELD_NAME_MAP, {})
        model = build_page_print("1065-p1", ORDER, {"1a": "1.00"}, CAPTIONS)
        self.assertTrue(all(r.field_id is None for r in model.rows))

    def test_field_mapping_hook_is_used_when_supplied(self):
        model = build_page_print(
            "1065-p1", ORDER, {"1a": "1.00"}, CAPTIONS,
            field_map={("1065-p1", "1a"): "SYNTHETIC_FIELD_A"},
        )
        self.assertEqual(model.rows[0].field_id, "SYNTHETIC_FIELD_A")
        self.assertIsNone(model.rows[1].field_id)

    def test_render_text_has_each_line_once_in_order(self):
        text = render_text(build_page_print("1065-p1", ORDER, {"1a": "1.00", "1c": "2", "2": "3", "3": "4"}, CAPTIONS))
        positions = [text.index(f" {line}  ") for line in ORDER]
        self.assertEqual(positions, sorted(positions))


class ChainPagePrintTests(unittest.TestCase):
    def test_page_one_totals_reconcile(self):
        from decimal import Decimal
        lines = {key: Decimal("0.00") for key in ("1c", "2", "3", "4", "5", "6", "7",
                                                    "8", "9", "10", "11", "12", "13", "14", "15",
                                                    "16c", "17", "18", "19", "20", "21", "22", "23")}
        lines.update({"1c": Decimal("100.00"), "3": Decimal("100.00"), "8": Decimal("100.00"),
                      "23": Decimal("100.00")})
        lines["22"] = Decimal("0.00")
        lines["23"] = Decimal("99.00")
        with self.assertRaises(Form1065PrintError) as ctx:
            render_page1(lines)
        self.assertEqual(ctx.exception.diagnostic.line, "23")


class K1PrintTests(unittest.TestCase):
    K1_ORDER = ("1", "2", "3")
    K1_CAPTIONS = {"1": "Synthetic K-1 box one", "2": "Synthetic K-1 box two", "3": "Synthetic K-1 box three"}

    def test_k1_model_uses_k1_form_label_and_captions(self):
        model = build_k1_print(self.K1_ORDER, {"1": "250.00", "2": "-10.00", "3": "0.00"}, self.K1_CAPTIONS)
        self.assertEqual(model.form, "Schedule K-1 (Form 1065)")
        self.assertEqual([r.caption for r in model.rows], list(self.K1_CAPTIONS.values()))
        self.assertTrue(model.complete)

    def test_k1_missing_caption_is_refused(self):
        captions = dict(self.K1_CAPTIONS)
        del captions["3"]
        with self.assertRaisesRegex(ValueError, "caption"):
            build_k1_print(self.K1_ORDER, {"1": "1.00"}, captions)

    def test_k1_unknown_box_is_refused(self):
        with self.assertRaisesRegex(ValueError, "unknown line"):
            build_k1_print(self.K1_ORDER, {"9": "1.00"}, self.K1_CAPTIONS)


if __name__ == "__main__":
    unittest.main()
