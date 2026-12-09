import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990ez import compute, review_record


REV = {name: "0" for name in ("contributions", "program_service", "membership", "investment", "other_revenue")}
EXP = {name: "0" for name in ("grants", "salaries", "professional_fees", "occupancy", "other_expenses")}


class Form990EZTests(unittest.TestCase):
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
