import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990ez_print import render


class Form990EZPrintTests(unittest.TestCase):
    def test_render_includes_captions_and_draft_banner(self):
        result = {"total_revenue": Decimal("100.00"), "total_expenses": Decimal("40.00"),
                  "excess_or_deficit": Decimal("60.00"),
                  "beginning_net_assets": Decimal("10.00"),
                  "other_changes": Decimal("0.00"),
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

    def test_render_includes_balance_sheet_totals_when_present(self):
        result = {"total_revenue": Decimal("100.00"), "total_expenses": Decimal("40.00"),
                  "excess_or_deficit": Decimal("60.00"),
                  "beginning_net_assets": Decimal("10.00"),
                  "other_changes": Decimal("0.00"),
                  "ending_net_assets": Decimal("70.00"),
                  "balance_sheet": {"total_assets": Decimal("100.00"),
                                    "liabilities": Decimal("30.00"),
                                    "net_assets": Decimal("70.00"),
                                    "total_liabilities_net_assets": Decimal("100.00")}}
        text = render(result)
        self.assertIn("Total assets", text)
        self.assertIn("100.00", text)

    def test_render_includes_other_changes_line(self):
        result = {"total_revenue": "100.00", "total_expenses": "40.00",
                  "excess_or_deficit": "60.00", "beginning_net_assets": "10.00",
                  "other_changes": "5.00", "ending_net_assets": "75.00"}
        text = render(result)
        self.assertIn("Line 20", text)
        self.assertIn("Other changes in net assets", text)

    def test_net_asset_rollforward_must_reconcile(self):
        result = {"total_revenue": "100.00", "total_expenses": "40.00",
                  "excess_or_deficit": "60.00", "beginning_net_assets": "10.00",
                  "other_changes": "5.00", "ending_net_assets": "74.00"}
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "22")

    def test_balance_sheet_net_assets_must_tie_to_line_22(self):
        result = {"total_revenue": "100.00", "total_expenses": "40.00",
                  "excess_or_deficit": "60.00", "beginning_net_assets": "10.00",
                  "other_changes": "5.00", "ending_net_assets": "75.00",
                  "balance_sheet": {"total_assets": "100.00", "liabilities": "20.00",
                                    "net_assets": "80.00", "total_liabilities_net_assets": "100.00"}}
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "balance sheet line 30")
