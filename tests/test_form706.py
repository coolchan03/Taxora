import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form706 import compute, review_record


GROSS = {name: "0" for name in (
    "real_estate", "stocks_and_bonds", "cash", "insurance", "joint_property",
    "business_interests", "transfers", "annuities", "trusts", "other_property")}
DEDUCTIONS = {name: "0" for name in (
    "debts", "mortgages", "funeral_expenses", "administration_expenses",
    "charitable_deduction", "marital_deduction", "other_deductions")}


class Form706Tests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"tax_year":2025,"gross_estate":{k:"0.00" for k in GROSS},
                              "deductions":{k:"0.00" for k in DEDUCTIONS},"adjusted_taxable_gifts":"0.00",
                              "portability_election":False,"gst_tax":False,"valuation_method":None})
        self.assertEqual(result["taxable_estate"],Decimal("0.00"))
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({})
    def test_gross_and_taxable_estate_arithmetic(self):
        gross = dict(GROSS, real_estate="1000000", cash="250000")
        deductions = dict(DEDUCTIONS, debts="50000", charitable_deduction="100000")
        result = compute(tax_year=2025, gross_estate=gross, deductions=deductions,
                         adjusted_taxable_gifts="200000")
        self.assertEqual(result["gross_estate_total"], Decimal("1250000.00"))
        self.assertEqual(result["deductions_total"], Decimal("150000.00"))
        self.assertEqual(result["taxable_estate"], Decimal("1100000.00"))
        self.assertEqual(result["taxable_base_before_credits"], Decimal("1300000.00"))

    def test_zero_floor_is_applied(self):
        result = compute(tax_year=2025, gross_estate=GROSS, deductions=DEDUCTIONS,
                         adjusted_taxable_gifts="0")
        self.assertEqual(result["taxable_estate"], Decimal("0.00"))

    def test_unsupported_paths_are_structured(self):
        for kwargs in (
            {"tax_year": 2024},
            {"tax_year": 2025, "portability_election": True},
            {"tax_year": 2025, "gst_tax": True},
            {"tax_year": 2025, "valuation_method": "alternate"},
        ):
            args = dict(gross_estate=GROSS, deductions=DEDUCTIONS,
                        adjusted_taxable_gifts="0", **kwargs)
            with self.assertRaises(DiagnosticError) as ctx:
                compute(**args)
            self.assertEqual(ctx.exception.diagnostic.form, "Form 706")

    def test_missing_category_is_blocked(self):
        incomplete = dict(GROSS)
        del incomplete["cash"]
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gross_estate=incomplete, deductions=DEDUCTIONS,
                    adjusted_taxable_gifts="0")

    def test_non_string_amount_is_a_structured_refusal(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gross_estate=dict(GROSS, cash=1.25),
                    deductions=DEDUCTIONS, adjusted_taxable_gifts="0")
        self.assertEqual(ctx.exception.diagnostic.line, "gross estate cash")
