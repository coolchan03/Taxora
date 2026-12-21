import unittest
from datetime import date, datetime
from decimal import Decimal

from taxora import state_residency as sr


class CalendarAndPeriodTests(unittest.TestCase):
    def test_days_in_year_and_bounds(self):
        self.assertEqual(sr.days_in_year(2025), 365)
        self.assertEqual(sr.days_in_year(2024), 366)
        self.assertEqual(sr.year_bounds(2025), (date(2025, 1, 1), date(2025, 12, 31)))
        for bad in (2025.0, "2025", True, 0, -1, 10000):
            with self.subTest(year=bad), self.assertRaises(ValueError):
                sr.days_in_year(bad)

    def test_period_parses_dates_and_iso_strings(self):
        period = sr.ResidencyPeriod.of("2025-03-01", "2025-06-30")
        self.assertEqual(period.start, date(2025, 3, 1))
        self.assertEqual(period.end, date(2025, 6, 30))
        self.assertEqual(period.days, 122)
        self.assertEqual(sr.ResidencyPeriod.of(date(2025, 1, 1), date(2025, 1, 1)).days, 1)
        self.assertEqual(period.as_dict(), {"start": "2025-03-01", "end": "2025-06-30", "days": 122})

    def test_period_refuses_bad_dates(self):
        with self.assertRaises(ValueError):
            sr.ResidencyPeriod.of("2025-06-30", "2025-03-01")
        with self.assertRaises(ValueError):
            sr.ResidencyPeriod.of("03/01/2025", "2025-06-30")
        with self.assertRaises(ValueError):
            sr.ResidencyPeriod.of("2025-02-30", "2025-06-30")
        with self.assertRaises(ValueError):
            sr.ResidencyPeriod.of(datetime(2025, 3, 1, 9, 0), "2025-06-30")
        with self.assertRaises(ValueError):
            sr.ResidencyPeriod(20250301, 20250630)

    def test_validate_periods_sorts_and_refuses_overlap_or_outside_year(self):
        periods = [
            sr.ResidencyPeriod.of("2025-09-01", "2025-12-31"),
            sr.ResidencyPeriod.of("2025-01-01", "2025-05-31"),
        ]
        checked = sr.validate_periods(periods, 2025)
        self.assertEqual([p.start for p in checked], [date(2025, 1, 1), date(2025, 9, 1)])
        with self.assertRaises(ValueError):
            sr.validate_periods([sr.ResidencyPeriod.of("2025-01-01", "2025-06-01"), sr.ResidencyPeriod.of("2025-06-01", "2025-12-31")], 2025)
        with self.assertRaises(ValueError):
            sr.validate_periods([sr.ResidencyPeriod.of("2024-12-31", "2025-03-01")], 2025)
        with self.assertRaises(ValueError):
            sr.validate_periods([sr.ResidencyPeriod.of("2025-01-01", "2026-01-01")], 2025)
        with self.assertRaises(ValueError):
            sr.validate_periods([], 2025)
        self.assertEqual(sr.validate_periods([], 2025, allow_empty=True), ())
        with self.assertRaises(ValueError):
            sr.validate_periods(["2025-01-01..2025-03-01"], 2025)

    def test_residency_status_and_resident_days(self):
        self.assertEqual(sr.residency_status([], 2025), sr.NONRESIDENT)
        full = [sr.ResidencyPeriod.of("2025-01-01", "2025-12-31")]
        self.assertEqual(sr.residency_status(full, 2025), sr.RESIDENT)
        self.assertTrue(sr.is_full_year(full, 2025))
        self.assertEqual(sr.resident_days(full, 2025), 365)
        split = [
            sr.ResidencyPeriod.of("2025-01-01", "2025-06-30"),
            sr.ResidencyPeriod.of("2025-07-01", "2025-12-31"),
        ]
        self.assertTrue(sr.is_full_year(split, 2025))
        self.assertEqual(sr.residency_status(split, 2025), sr.RESIDENT)
        part = [sr.ResidencyPeriod.of("2025-01-01", "2025-06-30")]
        self.assertEqual(sr.residency_status(part, 2025), sr.PART_YEAR_RESIDENT)
        self.assertFalse(sr.is_full_year(part, 2025))
        self.assertEqual(sr.resident_days(part, 2025), 181)
        self.assertEqual(sr.resident_days([], 2025), 0)
        gap = [
            sr.ResidencyPeriod.of("2025-01-01", "2025-03-31"),
            sr.ResidencyPeriod.of("2025-06-01", "2025-12-31"),
        ]
        self.assertFalse(sr.is_full_year(gap, 2025))
        self.assertEqual(sr.residency_status(gap, 2025), sr.PART_YEAR_RESIDENT)

    def test_leap_year_full_period(self):
        leap = [sr.ResidencyPeriod.of("2024-01-01", "2024-12-31")]
        self.assertEqual(sr.resident_days(leap, 2024), 366)
        self.assertTrue(sr.is_full_year(leap, 2024))


class ProrationTests(unittest.TestCase):
    def test_factor_exact_ends_and_rounding(self):
        self.assertEqual(sr.proration_factor(0, 2025), Decimal("0"))
        self.assertEqual(sr.proration_factor(365, 2025), Decimal("1"))
        self.assertEqual(sr.proration_factor(366, 2024), Decimal("1"))
        self.assertEqual(sr.proration_factor(1, 2025), Decimal("0.002739726027"))
        self.assertEqual(sr.proration_factor(182, 2025), Decimal("0.498630136986"))
        self.assertEqual(sr.proration_factor(183, 2025), Decimal("0.501369863014"))
        self.assertEqual(sr.proration_factor(183, 2024), Decimal("0.500000000000"))

    def test_factor_refuses_bad_days(self):
        for bad in (-1, 366, 182.5, True, "182", None):
            with self.subTest(days=bad), self.assertRaises(ValueError):
                sr.proration_factor(bad, 2025)
        with self.assertRaises(ValueError):
            sr.proration_factor(183, 2024 + 0.0)

    def test_allocate_by_days_splits_and_adds_back(self):
        result = sr.allocate_by_days("1000.00", 182, 2025)
        self.assertEqual(result["resident"], Decimal("498.63"))
        self.assertEqual(result["nonresident"], Decimal("501.37"))
        self.assertEqual(result["resident"] + result["nonresident"], Decimal("1000.00"))
        self.assertEqual(result["total_days"], 365)
        self.assertEqual(result["factor"], Decimal("0.498630136986"))

        full = sr.allocate_by_days("1000.00", 365, 2025)
        self.assertEqual(full["resident"], Decimal("1000.00"))
        self.assertEqual(full["nonresident"], Decimal("0.00"))
        none = sr.allocate_by_days("1000.00", 0, 2025)
        self.assertEqual(none["resident"], Decimal("0.00"))
        self.assertEqual(none["nonresident"], Decimal("1000.00"))

    def test_allocate_rounds_half_up_to_the_cent(self):
        # 183 of 366 days in leap year 2024 is exactly one half.
        half = sr.allocate_by_days("0.01", 183, 2024)
        self.assertEqual(half["factor"], Decimal("0.500000000000"))
        self.assertEqual(half["resident"], Decimal("0.01"))
        self.assertEqual(half["nonresident"], Decimal("0.00"))
        # ROUND_HALF_UP rounds a tie away from zero for negative income too.
        negative = sr.allocate_by_days("-0.03", 73, 2025)  # factor exactly 0.2
        self.assertEqual(negative["factor"], Decimal("0.200000000000"))
        self.assertEqual(negative["resident"], Decimal("-0.01"))
        self.assertEqual(negative["nonresident"], Decimal("-0.02"))
        self.assertEqual(negative["resident"] + negative["nonresident"], Decimal("-0.03"))

    def test_allocate_refuses_floats_and_bad_amounts(self):
        for bad in (1000.0, True, "12.345", "abc", float("nan")):
            with self.subTest(amount=bad), self.assertRaises(ValueError):
                sr.allocate_by_days(bad, 182, 2025)
        self.assertEqual(sr.allocate_by_days(Decimal("12.5"), 365, 2025)["resident"], Decimal("12.50"))

    def test_parts_always_add_back(self):
        for days in (0, 1, 73, 181, 182, 183, 364, 365):
            for amount in ("0.01", "1.00", "12345.67", "-50.25"):
                with self.subTest(days=days, amount=amount):
                    result = sr.allocate_by_days(amount, days, 2025)
                    self.assertEqual(result["resident"] + result["nonresident"], Decimal(amount))
                    self.assertEqual(result["resident"].as_tuple().exponent, -2)


class PartYearAndNonresidentTests(unittest.TestCase):
    def test_prorated_only_matches_allocate_by_days(self):
        pooled = sr.allocate_by_days("80000.00", 182, 2025)
        result = sr.part_year_income("80000.00", 182, 2025)
        self.assertEqual(result["state_share"], pooled["resident"])
        self.assertEqual(result["other_share"], pooled["nonresident"])
        self.assertEqual(result["directly_allocated"], Decimal("0.00"))
        self.assertEqual(result["state_share"] + result["other_share"], Decimal("80000.00"))

    def test_direct_allocation_plus_prorated_pool(self):
        result = sr.part_year_income("100000.00", 182, 2025, directly_allocated="20000.00")
        self.assertEqual(result["directly_allocated"], Decimal("20000.00"))
        self.assertEqual(result["prorated_resident"], Decimal("39890.41"))
        self.assertEqual(result["state_share"], Decimal("59890.41"))
        self.assertEqual(result["other_share"], Decimal("40109.59"))
        self.assertEqual(result["state_share"] + result["other_share"], Decimal("100000.00"))
        self.assertEqual(result["factor"], Decimal("0.498630136986"))

    def test_part_year_full_and_zero_days(self):
        full = sr.part_year_income("50000.00", 365, 2025, directly_allocated="5000.00")
        self.assertEqual(full["state_share"], Decimal("50000.00"))
        self.assertEqual(full["other_share"], Decimal("0.00"))
        none = sr.part_year_income("50000.00", 0, 2025, directly_allocated="5000.00")
        self.assertEqual(none["state_share"], Decimal("5000.00"))
        self.assertEqual(none["other_share"], Decimal("45000.00"))

    def test_part_year_refuses_over_allocation_and_loss_direct(self):
        with self.assertRaises(ValueError):
            sr.part_year_income("100.00", 182, 2025, directly_allocated="100.01")
        with self.assertRaises(ValueError):
            sr.part_year_income("100.00", 182, 2025, directly_allocated="-1.00")
        with self.assertRaises(ValueError):
            sr.part_year_income("-100.00", 182, 2025, directly_allocated="10.00")
        loss = sr.part_year_income("-100.00", 182, 2025)
        self.assertEqual(loss["state_share"] + loss["other_share"], Decimal("-100.00"))
        with self.assertRaises(ValueError):
            sr.part_year_income("100.00", 400, 2025)

    def test_nonresident_taxable_income(self):
        self.assertEqual(sr.nonresident_taxable_income("100000.00", "25000.00"), Decimal("25000.00"))
        self.assertEqual(sr.nonresident_taxable_income("100000.00", 0), Decimal("0.00"))
        self.assertEqual(sr.nonresident_taxable_income("100000.00", 2500), Decimal("2500.00"))
        self.assertEqual(sr.nonresident_taxable_income("-500.00", "0"), Decimal("0.00"))
        with self.assertRaises(ValueError):
            sr.nonresident_taxable_income("100000.00", "100000.01")
        with self.assertRaises(ValueError):
            sr.nonresident_taxable_income("100000.00", "-1.00")
        with self.assertRaises(ValueError):
            sr.nonresident_taxable_income("-500.00", "100.00")
        with self.assertRaises(ValueError):
            sr.nonresident_taxable_income("100000.00", 25000.0)

    def test_no_state_rates_or_forms_are_applied_here(self):
        self.assertFalse(hasattr(sr, "RATE"))
        self.assertEqual(sr.RESIDENCY_STATUSES, ("resident", "part_year_resident", "nonresident"))


if __name__ == "__main__":
    unittest.main()
