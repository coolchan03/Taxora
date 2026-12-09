import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form709 import compute, review_record


TAX_REVIEW = {
    "prior_taxable_gifts": "0.00",
    "dsue_amount": "0.00",
    "restored_exclusion_amount": "0.00",
    "foreign_gift_tax_credit": "0.00",
    "extension_payments": "0.00",
}


class Form709Tests(unittest.TestCase):
    def test_review_record(self):
        result = review_record({"tax_year": 2025, "gifts": {"child": "20000.00"},
                                "gift_splitting": False, "future_interest": False,
                                "gst_allocations": None})
        self.assertEqual(result["total_taxable_gifts_after_exclusion"], Decimal("1000.00"))

    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({"tax_year": 2025, "gifts": {"child": "1"},
                           "gift_splitting": False, "future_interest": False,
                           "gst_allocations": None, "extra": True})

    def test_annual_exclusion_is_applied_per_donee(self):
        result = compute(tax_year=2025, gifts={"child-a": "19000", "child-b": "20000"})
        self.assertEqual(result["total_gifts"], Decimal("39000.00"))
        self.assertEqual(result["total_taxable_gifts_after_exclusion"], Decimal("1000.00"))
        self.assertEqual(result["donees"][1]["taxable_gift"], Decimal("1000.00"))

    def test_small_gift_is_fully_excluded(self):
        result = compute(tax_year=2025, gifts={"friend": "100"})
        self.assertEqual(result["donees"][0]["annual_exclusion"], Decimal("100.00"))
        self.assertEqual(result["donees"][0]["taxable_gift"], Decimal("0.00"))

    def test_unsupported_paths_are_structured(self):
        cases = (
            {"tax_year": 2024, "gifts": {"a": "1"}},
            {"tax_year": 2025, "gifts": {"a": "1"}, "gift_splitting": True},
            {"tax_year": 2025, "gifts": {"a": "1"}, "future_interest": True},
            {"tax_year": 2025, "gifts": {"a": "1"}, "gst_allocations": {"a": "1"}},
        )
        for kwargs in cases:
            with self.assertRaises(DiagnosticError) as ctx:
                compute(**kwargs)
            self.assertEqual(ctx.exception.diagnostic.form, "Form 709")

    def test_invalid_gift_input_is_blocked(self):
        for gifts in ({}, {"": "1"}, {"a": "-1"}):
            with self.assertRaises(DiagnosticError):
                compute(tax_year=2025, gifts=gifts)

    def test_non_string_gift_amount_is_a_structured_refusal(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gifts={"child": 1.25})
        self.assertEqual(ctx.exception.diagnostic.line, "gift to child")

    def test_first_period_gift_tax_uses_2025_unified_credit(self):
        result = compute(tax_year=2025, gifts={"child": "15000000.00"},
                         tax_review=TAX_REVIEW)
        tax = result["gift_tax"]
        self.assertEqual(tax["1"], Decimal("14981000.00"))
        self.assertEqual(tax["7"], Decimal("5541800.00"))
        self.assertEqual(tax["19"], Decimal("396400.00"))

    def test_review_record_accepts_explicit_tax_review(self):
        record = {"tax_year": 2025, "gifts": {"child": "15000000.00"},
                  "gift_splitting": False, "future_interest": False,
                  "gst_allocations": None, "tax_review": TAX_REVIEW}
        self.assertEqual(review_record(record)["gift_tax"]["19"], Decimal("396400.00"))

    def test_first_period_gift_tax_refuses_prior_taxable_gifts(self):
        tax_review = dict(TAX_REVIEW, prior_taxable_gifts="100.00")
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gifts={"child": "20000.00"},
                    tax_review=tax_review)
