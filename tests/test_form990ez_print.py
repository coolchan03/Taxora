import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990ez_print import render


class Form990EZPrintTests(unittest.TestCase):
    def test_render_includes_captions_and_draft_banner(self):
        result = {"total_revenue": Decimal("100.00"), "total_expenses": Decimal("40.00"),
                  "excess_or_deficit": Decimal("60.00"),
                  "beginning_net_assets": Decimal("10.00"),
                  "ending_net_assets": Decimal("70.00")}
        text = render(result)
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Form 990-EZ (2025)", text)
        self.assertIn("Total revenue", text)
        self.assertIn("70.00", text)

    def test_incomplete_result_is_structured(self):
        with self.assertRaises(DiagnosticError) as ctx:
            render({})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 990-EZ")
