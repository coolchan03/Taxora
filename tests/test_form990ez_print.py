import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990ez import compute
from taxora.form990ez_print import render
from test_form990ez import REV, EXP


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

    def test_net_asset_rollforward_line_21_must_reconcile(self):
        result = {"total_revenue": "100.00", "total_expenses": "40.00",
                  "excess_or_deficit": "60.00", "beginning_net_assets": "10.00",
                  "other_changes": "5.00", "ending_net_assets": "74.00"}
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "21")

    def test_balance_sheet_net_assets_must_tie_to_line_21(self):
        result = {"total_revenue": "100.00", "total_expenses": "40.00",
                  "excess_or_deficit": "60.00", "beginning_net_assets": "10.00",
                  "other_changes": "5.00", "ending_net_assets": "75.00",
                  "balance_sheet": {"total_assets": "100.00", "liabilities": "20.00",
                                    "net_assets": "80.00", "total_liabilities_net_assets": "100.00"}}
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "balance sheet line 27")

    def test_render_two_period_balance_sheet_uses_official_2025_line_numbers(self):
        result = compute(tax_year=2025, revenue=REV, expenses=EXP,
                         beginning_net_assets="1000", balance_sheet={
            "beginning": {"cash": "1200", "land_buildings_equipment": "500",
                          "other_assets": "100", "liabilities": "800", "net_assets": "1000"},
            "end": {"cash": "1500", "land_buildings_equipment": "500",
                    "other_assets": "100", "liabilities": "1100", "net_assets": "1000"},
        })
        text = render(result)
        self.assertIn("Line 22  Cash, savings, and investments", text)
        self.assertIn("Line 25  Total assets", text)
        self.assertIn("Line 26  Total liabilities", text)
        self.assertIn("Line 27  Net assets or fund balances", text)
        self.assertIn("Beginning of year", text)
        self.assertIn("End of year", text)

    def test_render_includes_program_service_accomplishments(self):
        result = compute(tax_year=2025, revenue=REV,
                         expenses=dict(EXP, salaries="50000"),
                         beginning_net_assets="0", program_services=[
            {"description": "Food assistance", "expenses": "30000",
             "grants": "5000", "foreign_grants": False},
            {"description": "Youth education", "expenses": "20000",
             "grants": "0", "foreign_grants": True},
        ])
        text = render(result)
        self.assertIn("Part III program services", text)
        self.assertIn("Food assistance", text)
        self.assertIn("Line 32  Total program service expenses", text)
        self.assertIn("50,000.00", text)

    def test_render_includes_part_one_other_revenue_lines(self):
        result = compute(tax_year=2025, revenue={
            "contributions": "1000", "program_service": "500", "membership": "100",
            "investment": "50", "other_revenue": "30",
        }, expenses=EXP, beginning_net_assets="0", revenue_details={
            "asset_sale_proceeds": "10000", "asset_sale_basis_expenses": "12000",
            "gaming_gross": "200", "fundraising_gross": "300",
            "event_direct_expenses": "600", "inventory_sales": "400",
            "inventory_cost_of_goods_sold": "250",
        })
        text = render(result)
        self.assertIn("Line  1  Contributions", text)
        self.assertIn("Line  9  Total revenue", text)
        self.assertIn("Line 5c", text)
        self.assertIn("-2,000.00", text)
        self.assertIn("Line 6d", text)
        self.assertIn("Line 7c", text)

    def test_render_refuses_line_9_that_does_not_match_revenue_lines(self):
        result = compute(tax_year=2025, revenue=REV, expenses=EXP,
                         beginning_net_assets="0")
        result["total_revenue"] = Decimal("1.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "9")

    def test_render_includes_detailed_expense_lines(self):
        result = compute(tax_year=2025, revenue=REV, expenses={
            "grants": "100", "member_benefits": "200", "salaries": "300",
            "professional_fees": "40", "occupancy": "50",
            "printing_postage_shipping": "60", "other_expenses": "70",
        }, beginning_net_assets="0")
        text = render(result)
        self.assertIn("Line 11  Benefits paid to or for members", text)
        self.assertIn("Line 15  Printing, publications, postage, and shipping", text)
        self.assertIn("Line 17  Total expenses", text)

    def test_render_surfaces_form_990_ineligibility(self):
        result = compute(tax_year=2025, revenue=REV, expenses=EXP,
                         beginning_net_assets="0", eligibility_review={
            "gross_receipts": "200000", "total_assets": "0",
        })
        text = render(result)
        self.assertIn("Recommended return: Form 990", text)
