import unittest

from taxora import form8949_print as p
from taxora.diagnostics import DiagnosticError


class Form8949PrintTests(unittest.TestCase):
    def test_rows_are_printed_in_box_order_with_reconciliation(self):
        rows = [{"box": "A", "description": "Stock", "proceeds": "100.00", "cost": "40.00", "adjustment": "0.00", "code": "", "reviewed": True}]
        text = p.render(rows, fileable=False)
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Box A", text)
        self.assertIn("Stock", text)
        self.assertIn("Schedule D line 1b", text)
        self.assertIn("60.00", text)

    def test_unknown_box_is_refused(self):
        row = {"box": "Z", "description": "bad", "proceeds": "1.00", "cost": "0.00", "adjustment": "0.00", "code": "", "reviewed": True}
        with self.assertRaises(DiagnosticError) as ctx:
            p.render([row])
        self.assertEqual(ctx.exception.diagnostic.form, "Form 8949")
        self.assertEqual(ctx.exception.diagnostic.line, "box")

    def test_large_decimal_totals_are_not_float_rounded(self):
        row = {"box": "A", "description": "Asset", "proceeds": "100000000000.01", "cost": "0.00", "adjustment": "0.00", "code": "", "reviewed": True}
        self.assertIn("100,000,000,000.01", p.render([row]))


if __name__ == "__main__":
    unittest.main()
