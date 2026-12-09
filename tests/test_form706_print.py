import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form706 import compute
from taxora.form706_print import render


class Form706PrintTests(unittest.TestCase):
    def result(self):
        return {"tax_year": 2025, "gross_estate_total": Decimal("1250000.00"),
                "deductions_total": Decimal("150000.00"),
                "adjusted_taxable_gifts": Decimal("200000.00"),
                "taxable_estate": Decimal("1100000.00"),
                "taxable_base_before_credits": Decimal("1300000.00")}

    def test_render_includes_draft_banner_and_taxable_base(self):
        text = render(self.result())
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Taxable base before credits", text)
        self.assertIn("1,300,000.00", text)

    def test_render_includes_calculated_part_ii_lines(self):
        result = self.result()
        result["estate_tax"] = {line: Decimal("0.00") for line in (
            "1", "2", "3c", "4", "5", "6", "7", "8", "9e", "11", "12",
            "17", "18", "20", "21", "22", "23a")}
        result["estate_tax"]["7"] = Decimal("123.00")
        text = render(result)
        self.assertIn("Line 7", text)
        self.assertIn("123.00", text)

    def test_render_includes_calculated_line_7_history_rows(self):
        result = compute(
            tax_year=2025,
            gross_estate={key: "0" for key in (
                "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
                "business_interests", "transfers", "annuities", "trusts", "other_property")},
            deductions={key: "0" for key in (
                "debts", "mortgages", "funeral_expenses", "administration_expenses",
                "charitable_deduction", "marital_deduction", "other_deductions")},
            adjusted_taxable_gifts="15000000", tax_review={
                "gift_tax_payable": "0", "state_death_tax_deduction": "0",
                "dsue_amount": "0", "restored_exclusion_amount": "0",
                "applicable_credit_adjustment": "0", "foreign_death_tax_credit": "0",
                "prior_transfer_credit": "0", "pre1977_gift_tax_credit": "0",
                "canadian_protocol_credit": "0", "prior_payments": "0",
            }, line7_review={"pre1977_specific_exemption": "0",
                             "pre1977_taxable_gifts": "0",
                             "special_gift_tax_adjustments_confirmed_zero": True,
                             "periods": [
                {"period": "2025", "taxable_gifts": "15000000",
                 "dsue_restored_exclusion_applied": "0"}]})
        text = render(result)
        self.assertIn("Gift period 2025", text)
        self.assertIn("Line 7 Worksheet - Part B", text)
        self.assertIn("404,000.00", text)

    def test_render_includes_prior_spouse_dsue_schedule(self):
        tax_review = {
            "gift_tax_payable": "0", "state_death_tax_deduction": "0",
            "dsue_amount": "2200000", "restored_exclusion_amount": "0",
            "applicable_credit_adjustment": "0", "foreign_death_tax_credit": "0",
            "prior_transfer_credit": "0", "pre1977_gift_tax_credit": "0",
            "canadian_protocol_credit": "0", "prior_payments": "0",
        }
        result = compute(
            tax_year=2025,
            gross_estate={key: "0" for key in (
                "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
                "business_interests", "transfers", "annuities", "trusts", "other_property")},
            deductions={key: "0" for key in (
                "debts", "mortgages", "funeral_expenses", "administration_expenses",
                "charitable_deduction", "marital_deduction", "other_deductions")},
            adjusted_taxable_gifts="0", tax_review=tax_review,
            prior_dsue_review={
                "decedent_date_of_death": "2025-12-31",
                "decedent_was_surviving_spouse_confirmed": True,
                "all_elected_prior_spouses_included": True,
                "spouses": [
                    {"name": "First spouse", "date_of_death": "2015-10-01",
                     "portability_election": True, "dsue_received": "1000000",
                     "uses": [{"gift_date": "2016-06-01", "amount": "200000"}]},
                    {"name": "Last spouse", "date_of_death": "2020-05-01",
                     "portability_election": True, "dsue_received": "2000000",
                     "uses": [{"gift_date": "2021-07-01", "amount": "300000"}]},
                ],
            })
        text = render(result)
        self.assertIn("Part VI, Section D", text)
        self.assertIn("First spouse", text)
        self.assertIn("Last spouse", text)
        self.assertIn("2,200,000.00", text)

    def test_render_rejects_prior_dsue_totals_that_do_not_reconcile(self):
        result = {**self.result(), "prior_dsue": {"return_complete": False,
            "section_d": {"1": {"A": "Last spouse", "B": "2020-05-01", "C": True,
                "D": Decimal("1000"), "E": Decimal("0"), "F": [], "G": Decimal("1000")},
                "2": [], "3": Decimal("0"), "4": Decimal("2000")}}}
        result["estate_tax"] = {line: Decimal("0") for line in (
            "1", "2", "3c", "4", "5", "6", "7", "8", "9e", "11", "12",
            "17", "18", "20", "21", "22", "23a")}
        result["estate_tax"]["9b"] = Decimal("2000")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "Part VI Section D")

    def test_incomplete_result_is_structured(self):
        with self.assertRaises(DiagnosticError):
            render({})

    def test_totals_must_reconcile(self):
        result = self.result()
        result["taxable_base_before_credits"] = Decimal("1300001.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "taxable base")


if __name__ == "__main__":
    unittest.main()
