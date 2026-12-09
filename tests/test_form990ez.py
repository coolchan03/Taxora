import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990ez import SOURCE_EVIDENCE, check_eligibility, compute, review_record


REV = {name: "0" for name in ("contributions", "program_service", "membership", "investment", "other_revenue")}
EXP = {name: "0" for name in ("grants", "salaries", "professional_fees", "occupancy", "other_expenses")}


class Form990EZTests(unittest.TestCase):
    def test_990ez_eligibility_uses_strict_filing_thresholds(self):
        eligible = check_eligibility(gross_receipts="199999.99", total_assets="499999.99")
        self.assertTrue(eligible["eligible_for_990ez"])
        self.assertEqual(eligible["recommended_form"], "990-EZ")
        for facts in ({"gross_receipts": "200000", "total_assets": "0"},
                      {"gross_receipts": "0", "total_assets": "500000"}):
            result = check_eligibility(**facts)
            self.assertFalse(result["eligible_for_990ez"])
            self.assertEqual(result["recommended_form"], "990")

    def test_990ez_eligibility_requires_reviewed_receipts_and_assets(self):
        with self.assertRaises(DiagnosticError) as ctx:
            check_eligibility(gross_receipts=None, total_assets="0")
        self.assertEqual(ctx.exception.diagnostic.line, "gross receipts")

    def test_result_carries_verified_form_and_instruction_sources(self):
        result = compute(tax_year=2025, revenue=REV, expenses=EXP,
                         beginning_net_assets="0")
        self.assertEqual(result["source_evidence"], SOURCE_EVIDENCE)
        self.assertEqual(set(SOURCE_EVIDENCE), {"form990ez", "form990ez_instructions"})

    def test_review_record(self):
        result=review_record({"tax_year":2025,"revenue":REV,"expenses":EXP,"beginning_net_assets":"0",
                              "other_changes":"0","private_foundation":False,"investment_income_tax":False,
                              "balance_sheet":None})
        self.assertEqual(result["ending_net_assets"],Decimal("0.00"))
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({})
    def test_part_one_and_two_arithmetic(self):
        result = compute(tax_year=2025, revenue=dict(REV, contributions="100000", program_service="25000"),
                         expenses=dict(EXP, salaries="50000", grants="10000"),
                         beginning_net_assets="200000", other_changes="5000")
        self.assertEqual(result["total_revenue"], Decimal("125000.00"))
        self.assertEqual(result["total_expenses"], Decimal("60000.00"))
        self.assertEqual(result["excess_or_deficit"], Decimal("65000.00"))
        self.assertEqual(result["ending_net_assets"], Decimal("270000.00"))

    def test_additional_part_one_revenue_lines_flow_into_line_9(self):
        result = compute(tax_year=2025, revenue={
            "contributions": "1000", "program_service": "500", "membership": "100",
            "investment": "50", "other_revenue": "30",
        }, expenses=EXP, beginning_net_assets="0", revenue_details={
            "asset_sale_proceeds": "10000", "asset_sale_basis_expenses": "12000",
            "gaming_gross": "200", "fundraising_gross": "300",
            "event_direct_expenses": "600", "inventory_sales": "400",
            "inventory_cost_of_goods_sold": "250",
        })
        self.assertEqual(result["revenue_details"]["5c"], Decimal("-2000.00"))
        self.assertEqual(result["revenue_details"]["6d"], Decimal("-100.00"))
        self.assertEqual(result["revenue_details"]["7c"], Decimal("150.00"))
        self.assertEqual(result["total_revenue"], Decimal("-270.00"))

    def test_additional_revenue_lines_require_every_reviewed_input(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=REV, expenses=EXP,
                    beginning_net_assets="0", revenue_details={"gaming_gross": "1"})
        self.assertEqual(ctx.exception.diagnostic.line, "revenue details")

    def test_detailed_expense_lines_10_through_17_are_calculated(self):
        result = compute(tax_year=2025, revenue=REV, expenses={
            "grants": "100", "member_benefits": "200", "salaries": "300",
            "professional_fees": "40", "occupancy": "50",
            "printing_postage_shipping": "60", "other_expenses": "70",
        }, beginning_net_assets="0")
        self.assertEqual(result["total_expenses"], Decimal("820.00"))
        self.assertEqual(result["expense_lines"]["11"], Decimal("200.00"))
        self.assertEqual(result["expense_lines"]["15"], Decimal("60.00"))

    def test_detailed_expense_mapping_requires_every_line(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=REV,
                    expenses={"grants": "100", "member_benefits": "200"},
                    beginning_net_assets="0")
        self.assertEqual(ctx.exception.diagnostic.line, "expenses")

    def test_unsupported_paths_are_structured(self):
        for kwargs in ({"tax_year": 2024}, {"tax_year": 2025, "private_foundation": True},
                       {"tax_year": 2025, "investment_income_tax": True}):
            args = dict(revenue=REV, expenses=EXP, beginning_net_assets="0", **kwargs)
            with self.assertRaises(DiagnosticError) as ctx:
                compute(**args)
            self.assertEqual(ctx.exception.diagnostic.form, "Form 990-EZ")

    def test_missing_category_is_blocked(self):
        incomplete = dict(REV)
        del incomplete["membership"]
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, revenue=incomplete, expenses=EXP,
                    beginning_net_assets="0")

    def test_non_string_amount_is_a_structured_refusal(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=dict(REV, contributions=1.25),
                    expenses=EXP, beginning_net_assets="0")
        self.assertEqual(ctx.exception.diagnostic.line, "revenue contributions")

    def test_balance_sheet_part_two_reconciles(self):
        result = compute(tax_year=2025, revenue=REV, expenses=EXP,
                         beginning_net_assets="2300", balance_sheet={
                             "cash": "1000", "land_buildings_equipment": "2000",
                             "other_assets": "500", "liabilities": "1200", "net_assets": "2300"})
        self.assertEqual(result["balance_sheet"]["total_assets"], Decimal("3500.00"))
        self.assertEqual(result["balance_sheet"]["total_liabilities_net_assets"], Decimal("3500.00"))

    def test_balance_sheet_mismatch_is_blocked(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=REV, expenses=EXP,
                    beginning_net_assets="0", balance_sheet={
                        "cash": "1000", "land_buildings_equipment": "0",
                        "other_assets": "0", "liabilities": "0", "net_assets": "900"})
        self.assertEqual(ctx.exception.diagnostic.line, "balance sheet totals")

    def test_balance_sheet_net_assets_tie_to_ending_net_assets(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=REV, expenses=EXP,
                    beginning_net_assets="100", balance_sheet={
                        "cash": "1000", "land_buildings_equipment": "0",
                        "other_assets": "0", "liabilities": "200", "net_assets": "800"})
        self.assertEqual(ctx.exception.diagnostic.line, "balance sheet net assets")

    def test_two_period_balance_sheet_reconciles_to_beginning_and_ending_assets(self):
        result = compute(tax_year=2025, revenue=REV, expenses=EXP,
                         beginning_net_assets="1000", balance_sheet={
            "beginning": {"cash": "1200", "land_buildings_equipment": "500",
                          "other_assets": "100", "liabilities": "800", "net_assets": "1000"},
            "end": {"cash": "1500", "land_buildings_equipment": "500",
                    "other_assets": "100", "liabilities": "1100", "net_assets": "1000"},
        })
        self.assertEqual(result["balance_sheet"]["beginning"]["total_assets"], Decimal("1800.00"))
        self.assertEqual(result["balance_sheet"]["end"]["total_assets"], Decimal("2100.00"))

    def test_two_period_balance_sheet_beginning_net_assets_must_tie_to_line_19(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=REV, expenses=EXP,
                    beginning_net_assets="1000", balance_sheet={
                "beginning": {"cash": "1000", "land_buildings_equipment": "0",
                              "other_assets": "0", "liabilities": "200", "net_assets": "800"},
                "end": {"cash": "1000", "land_buildings_equipment": "0",
                        "other_assets": "0", "liabilities": "0", "net_assets": "1000"},
            })
        self.assertEqual(ctx.exception.diagnostic.line, "balance sheet line 27 beginning")

    def test_program_service_lines_sum_to_line_32_and_fit_total_expenses(self):
        result = compute(tax_year=2025, revenue=REV,
                         expenses=dict(EXP, salaries="100000"),
                         beginning_net_assets="0", program_services=[
            {"description": "Food assistance", "expenses": "30000",
             "grants": "5000", "foreign_grants": False},
            {"description": "Youth education", "expenses": "20000",
             "grants": "0", "foreign_grants": True},
        ])
        self.assertEqual(result["total_program_service_expenses"], Decimal("50000.00"))
        self.assertEqual(result["program_services"][0]["line"], "28")
        self.assertEqual(result["program_services"][1]["line"], "29")

    def test_program_service_expenses_cannot_exceed_total_expenses(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=REV, expenses=EXP,
                    beginning_net_assets="0", program_services=[
                {"description": "Food assistance", "expenses": "1",
                 "grants": "0", "foreign_grants": False},
            ])
        self.assertEqual(ctx.exception.diagnostic.line, "32")

    def test_program_service_rows_are_bounded_and_structured(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=REV, expenses=EXP,
                    beginning_net_assets="0", program_services=[
                {"description": f"Program {i}", "expenses": "0",
                 "grants": "0", "foreign_grants": False} for i in range(5)
            ])
        self.assertEqual(ctx.exception.diagnostic.line, "program services")

    def test_501c3_requires_program_service_reporting(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, revenue=REV, expenses=EXP,
                    beginning_net_assets="0", exempt_status="501(c)(3)")
        self.assertEqual(ctx.exception.diagnostic.line, "Part III")
