"""Section 179 limits, tax year 2025 (Form 4562 instructions). Synthetic amounts only."""
import unittest
from decimal import Decimal

from taxora.section179 import MAXIMUM, PHASE_OUT_THRESHOLD, SOURCE, SUV_LIMIT, limit, review_record, suv_cap
from taxora.diagnostics import DiagnosticError


class LimitTests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"tax_year":2025,"placed_in_service_cost":"100000.00","suv_elected":"40000.00"})
        self.assertEqual(result["limit"],"2500000.00")
        self.assertEqual(result["suv_cap"],"31300.00")
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(ValueError):
            review_record({"tax_year":2025,"placed_in_service_cost":"1","suv_elected":"1","extra":True})
    def test_maximum_applies_at_or_below_the_threshold(self):
        self.assertEqual(limit(2025, "0.00"), MAXIMUM)
        self.assertEqual(limit(2025, "4000000.00"), Decimal("2500000.00"))

    def test_limit_is_reduced_dollar_for_dollar_above_four_million(self):
        self.assertEqual(limit(2025, "4500000.00"), Decimal("2000000.00"))

    def test_limit_reaches_zero_at_three_million_above_threshold(self):
        self.assertEqual(limit(2025, "6500000.00"), Decimal("0.00"))
        self.assertEqual(limit(2025, "9000000.00"), Decimal("0.00"))

    def test_exact_cents_in_the_phase_out(self):
        self.assertEqual(limit(2025, "4000000.01"), Decimal("2499999.99"))

    def test_other_years_are_refused(self):
        for year in (2024, 2026, 2010):
            with self.subTest(year=year), self.assertRaises(DiagnosticError) as ctx:
                limit(year, "1000.00")
            self.assertEqual(ctx.exception.diagnostic.line, "Part I")

    def test_negative_cost_is_rejected(self):
        with self.assertRaises(DiagnosticError) as ctx:
            limit(2025, "-1.00")
        self.assertEqual(ctx.exception.diagnostic.line, "1")

    def test_missing_cost_is_rejected(self):
        with self.assertRaises(ValueError):
            limit(2025, None)

    def test_source_is_pinned(self):
        self.assertEqual(SOURCE, "irs-4562-instructions-2025")
        self.assertEqual(PHASE_OUT_THRESHOLD, Decimal("4000000.00"))


class SuvTests(unittest.TestCase):
    def test_election_above_cap_is_limited(self):
        self.assertEqual(suv_cap(2025, "50000.00"), SUV_LIMIT)

    def test_election_below_cap_is_unchanged(self):
        self.assertEqual(suv_cap(2025, "12000.00"), Decimal("12000.00"))

    def test_other_years_are_refused(self):
        with self.assertRaises(ValueError):
            suv_cap(2024, "1.00")


if __name__ == "__main__":
    unittest.main()
