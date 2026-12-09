import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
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
