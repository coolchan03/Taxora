import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990 import form_990n_eligibility, review_record


class Form990Tests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"tax_year":2025,"organization_type":"other_exempt_organization",
                              "gross_receipts":"50000.00","terminated":False})
        self.assertTrue(result["eligible"])
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({"tax_year":2025,"organization_type":"other_exempt_organization",
                           "gross_receipts":"1","terminated":False,"extra":True})
    def test_threshold_is_inclusive(self):
        result = form_990n_eligibility(
            tax_year=2025,
            organization_type="other_exempt_organization",
            gross_receipts="50000.00",
        )
        self.assertTrue(result["eligible"])
        self.assertEqual(result["filing_form"], "990-N")
        self.assertEqual(result["gross_receipts"], Decimal("50000.00"))

    def test_over_threshold_routes_to_full_return(self):
        result = form_990n_eligibility(
            tax_year=2025,
            organization_type="other_exempt_organization",
            gross_receipts="50000.01",
        )
        self.assertFalse(result["eligible"])
        self.assertEqual(result["filing_form"], "990 or 990-EZ")

    def test_disqualifying_type_is_blocked(self):
        with self.assertRaises(DiagnosticError) as ctx:
            form_990n_eligibility(
                tax_year=2025,
                organization_type="private_foundation",
                gross_receipts="1000",
            )
        self.assertEqual(ctx.exception.diagnostic.form, "Form 990")
        self.assertEqual(ctx.exception.diagnostic.line, "filing form")

    def test_missing_and_invalid_inputs_are_blocked(self):
        for kwargs in (
            {"tax_year": 2025, "organization_type": "other_exempt_organization", "gross_receipts": None},
            {"tax_year": 2025, "organization_type": "other_exempt_organization", "gross_receipts": "-1"},
            {"tax_year": 2025, "organization_type": "unknown", "gross_receipts": "1"},
        ):
            with self.assertRaises(DiagnosticError):
                form_990n_eligibility(**kwargs)

    def test_termination_is_blocked(self):
        with self.assertRaises(DiagnosticError) as ctx:
            form_990n_eligibility(
                tax_year=2025,
                organization_type="other_exempt_organization",
                gross_receipts="1000",
                terminated=True,
            )
        self.assertEqual(ctx.exception.diagnostic.line, "termination")
