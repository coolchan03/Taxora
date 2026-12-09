import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form709 import compute
from taxora.form709_print import render


class Form709PrintTests(unittest.TestCase):
    def result(self):
        return {"tax_year": 2025, "annual_exclusion": Decimal("19000.00"),
                "donees": [{"donee": "child-a", "gift": Decimal("20000.00"),
                            "annual_exclusion": Decimal("19000.00"), "taxable_gift": Decimal("1000.00")}],
                "total_gifts": Decimal("20000.00"),
                "total_taxable_gifts_after_exclusion": Decimal("1000.00")}

    def test_render_includes_draft_banner_and_donee(self):
        text = render(self.result())
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("child-a", text)
        self.assertIn("1,000.00", text)

    def test_render_includes_reviewed_gift_tax_lines(self):
        result = compute(tax_year=2025, gifts={"child": "15000000.00"}, tax_review={
            "prior_taxable_gifts": "0", "prior_period_credit": "0",
            "specific_exemption_adjustment": "0", "dsue_amount": "0",
            "restored_exclusion_amount": "0", "foreign_gift_tax_credit": "0",
            "extension_payments": "0",
        })
        text = render(result)
        self.assertIn("Gift tax due (line 19): 396,400.00", text)
        self.assertIn("Overpayment (line 20a): 0.00", text)

    def test_render_reconciles_and_displays_gift_split_values(self):
        result = compute(
            tax_year=2025, gifts={"child": "23000.00"},
            spouse_gifts={"child": "20000.00"}, gift_splitting=True,
            gift_splitting_review={
                "eligibility_confirmed": True,
                "spousal_consent_obtained": True,
                "all_calendar_year_gifts_included": True,
            },
        )
        text = render(result)
        self.assertIn("Gift splitting", text)
        self.assertIn("21,500.00", text)
        self.assertIn("2,500.00", text)

    def test_incomplete_result_is_structured(self):
        with self.assertRaises(DiagnosticError):
            render({})

    def test_totals_must_reconcile_to_donee_rows(self):
        result = self.result()
        result["total_gifts"] = Decimal("20001.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "totals")

    def test_negative_annual_exclusion_is_refused(self):
        result = self.result()
        result["annual_exclusion"] = Decimal("-1.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "annual exclusion")

    def test_wrong_year_annual_exclusion_is_refused(self):
        result = self.result()
        result["annual_exclusion"] = Decimal("18000.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "annual exclusion")


if __name__ == "__main__":
    unittest.main()
