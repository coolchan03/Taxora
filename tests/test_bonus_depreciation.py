"""Special depreciation allowance, tax year 2025 (Form 4562 instructions). Synthetic amounts only."""
import unittest
from decimal import Decimal

from taxora.bonus_depreciation import allowance, rate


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
        for year in (2023, 2026):
            with self.subTest(year=year), self.assertRaises(ValueError):
                rate(year, acquired_after_jan19_2025=True, long_production_or_aircraft=False)

    def test_2024_is_60_percent_and_80_for_lpp_or_aircraft(self):
        # i4562--2024.pdf "What's New": 60% for 2024 placements, 80% long production/aircraft.
        self.assertEqual(rate(2024, acquired_after_jan19_2025=False, long_production_or_aircraft=False),
                         Decimal("0.60"))
        self.assertEqual(rate(2024, acquired_after_jan19_2025=False, long_production_or_aircraft=True),
                         Decimal("0.80"))
        self.assertEqual(allowance(2024, "1000.00", acquired_after_jan19_2025=False,
                                   long_production_or_aircraft=False), Decimal("600.00"))
        self.assertEqual(allowance(2024, "1000.01", acquired_after_jan19_2025=False,
                                   long_production_or_aircraft=False), Decimal("600.01"))

    def test_2024_refuses_2025_acquisition_categories(self):
        for kw in (dict(acquired_after_jan19_2025=True, long_production_or_aircraft=False),
                   dict(acquired_after_jan19_2025=False, long_production_or_aircraft=False, elect_transitional=True)):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                rate(2024, **kw)

    def test_non_boolean_flags_are_refused(self):
        with self.assertRaises(ValueError):
            rate(2025, acquired_after_jan19_2025="yes", long_production_or_aircraft=False)


class AllowanceTests(unittest.TestCase):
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
        with self.assertRaises(ValueError):
            allowance(2025, "-1.00", acquired_after_jan19_2025=True, long_production_or_aircraft=False)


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
            election_out_statement(2023, "7-year property")

    def test_2024_statement_same_wording(self):
        from taxora.bonus_depreciation import election_out_statement
        self.assertIn("7-year property", election_out_statement(2024, "7-year property"))

    def test_blank_class_refused(self):
        from taxora.bonus_depreciation import election_out_statement
        with self.assertRaises(ValueError):
            election_out_statement(2025, "  ")


class PlacedInServiceYears(unittest.TestCase):
    """2018-2024 Instructions for Form 4562, Special Depreciation Allowance."""

    def test_rates(self):
        from decimal import Decimal as D
        from taxora.bonus_depreciation import placed_in_service_rate as r
        self.assertEqual([r(y, acquired_after_sept27_2017=True, long_production_or_aircraft=False)
                          for y in range(2018, 2025)], [D("1.00")] * 5 + [D("0.80"), D("0.60")])
        self.assertEqual([r(y, acquired_after_sept27_2017=True, long_production_or_aircraft=True)
                          for y in (2023, 2024)], [D("1.00"), D("0.80")])
        self.assertEqual([r(y, acquired_after_sept27_2017=False, long_production_or_aircraft=False)
                          for y in (2018, 2019)], [D("0.40"), D("0.30")])
        self.assertEqual(r(2020, acquired_after_sept27_2017=False, long_production_or_aircraft=True), D("0.30"))
        for y, lpp in ((2020, False), (2021, True)):
            with self.assertRaises(ValueError):
                r(y, acquired_after_sept27_2017=False, long_production_or_aircraft=lpp)
        with self.assertRaises(ValueError):
            r(2017, acquired_after_sept27_2017=True, long_production_or_aircraft=False)
