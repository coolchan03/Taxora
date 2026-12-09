import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form709 import compute, review_record


class Form709Tests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"tax_year":2025,"gifts":{"child":"20000.00"},"gift_splitting":False,
                              "future_interest":False,"gst_allocations":None})
        self.assertEqual(result["total_taxable_gifts_after_exclusion"],Decimal("1000.00"))
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({"tax_year":2025,"gifts":{"child":"1"},"gift_splitting":False,
                           "future_interest":False,"gst_allocations":None,"extra":True})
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
