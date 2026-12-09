"""Special depreciation allowance, tax year 2025 (Form 4562 instructions). Synthetic amounts only."""
import unittest
from datetime import date
from decimal import Decimal

from taxora.bonus_depreciation import allowance, rate, rate_for_date, review_record
from taxora.bonus_depreciation import BonusDepreciationError
from taxora.diagnostics import DiagnosticError


class RateTests(unittest.TestCase):
    def test_after_jan19_2025_is_100_percent(self):
        self.assertEqual(rate(2025, acquired_after_jan19_2025=True, long_production_or_aircraft=False), Decimal("1.00"))

    def test_transitional_election_is_40_percent(self):
        self.assertEqual(rate(2025, acquired_after_jan19_2025=True, long_production_or_aircraft=False,
                              elect_transitional=True), Decimal("0.40"))

    def test_transitional_election_for_lpp_or_aircraft_is_60_percent(self):
        self.assertEqual(rate(2025, acquired_after_jan19_2025=True, long_production_or_aircraft=True,
                              elect_transitional=True), Decimal("0.60"))

    def test_before_jan20_2025_is_40_percent(self):
        self.assertEqual(rate(2025, acquired_after_jan19_2025=False, long_production_or_aircraft=False), Decimal("0.40"))

    def test_before_jan20_2025_lpp_or_aircraft_is_60_percent(self):
        self.assertEqual(rate(2025, acquired_after_jan19_2025=False, long_production_or_aircraft=True), Decimal("0.60"))

    def test_other_years_are_refused(self):
        for year in (2024, 2026):
            with self.subTest(year=year), self.assertRaises(DiagnosticError) as ctx:
                rate(year, acquired_after_jan19_2025=True, long_production_or_aircraft=False)
            self.assertIsInstance(ctx.exception, BonusDepreciationError)
            self.assertEqual(ctx.exception.diagnostic.line, "Part II")

    def test_non_boolean_flags_are_refused(self):
        with self.assertRaises(ValueError):
            rate(2025, acquired_after_jan19_2025="yes", long_production_or_aircraft=False)

    def test_statutory_boundary_dates_are_distinguished(self):
        self.assertEqual(rate_for_date(2025, date(2025, 1, 19), long_production_or_aircraft=False), Decimal("0.40"))
        self.assertEqual(rate_for_date(2025, date(2025, 1, 20), long_production_or_aircraft=False), Decimal("1.00"))

    def test_date_must_be_a_date_in_the_tax_year(self):
        with self.assertRaises(ValueError):
            rate_for_date(2025, date(2024, 12, 31), long_production_or_aircraft=False)


class AllowanceTests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"tax_year":2025,"depreciable_basis":"1000.00",
                              "rate_options":{"acquired_after_jan19_2025":True,
                                               "long_production_or_aircraft":False}})
        self.assertEqual(result["allowance"],"1000.00")
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(BonusDepreciationError):
            review_record({"tax_year":2025,"depreciable_basis":"1","rate_options":{},"extra":True})
    def test_full_expensing_exact_cents(self):
        self.assertEqual(allowance(2025, "12345.67", acquired_after_jan19_2025=True,
                                   long_production_or_aircraft=False), Decimal("12345.67"))

    def test_forty_percent_rounds_half_up_to_cents(self):
        # 1000.01 * 0.40 = 400.004 -> 400.00; 1000.03 * 0.40 = 400.012 -> 400.01
        self.assertEqual(allowance(2025, "1000.01", acquired_after_jan19_2025=False,
                                   long_production_or_aircraft=False), Decimal("400.00"))
        self.assertEqual(allowance(2025, "1000.03", acquired_after_jan19_2025=False,
                                   long_production_or_aircraft=False), Decimal("400.01"))

    def test_sixty_percent_half_cent_rounds_up(self):
        # 0.05 * 0.60 = 0.03 exactly; 0.01 * 0.60 = 0.006 -> 0.01
        self.assertEqual(allowance(2025, "0.01", acquired_after_jan19_2025=False,
                                   long_production_or_aircraft=True), Decimal("0.01"))

    def test_negative_basis_is_rejected(self):
        with self.assertRaises(DiagnosticError) as ctx:
            allowance(2025, "-1.00", acquired_after_jan19_2025=True, long_production_or_aircraft=False)
        self.assertEqual(ctx.exception.diagnostic.line, "Part II")


if __name__ == "__main__":
    unittest.main()


class ElectionOutStatementTests(unittest.TestCase):
    def test_statement_names_class_and_no_allowance(self):
        from taxora.bonus_depreciation import election_out_statement
        s = election_out_statement(2025, "7-year property")
        self.assertIn("7-year property", s)
        self.assertIn("you are not to claim any special depreciation allowance", s)

    def test_other_year_refused(self):
        from taxora.bonus_depreciation import election_out_statement
        with self.assertRaises(ValueError):
            election_out_statement(2024, "7-year property")

    def test_blank_class_refused(self):
        from taxora.bonus_depreciation import election_out_statement
        with self.assertRaises(ValueError):
            election_out_statement(2025, "  ")
