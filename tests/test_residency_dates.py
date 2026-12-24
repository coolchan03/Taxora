"""Hand-checked tests for the section 7701(b)(2) residency dates (taxora/residency_dates.py), 26 CFR 301.7701(b)-4."""
import unittest
from datetime import date

from taxora.residency_dates import residency_dates as f


class ResidencyDates(unittest.TestCase):
    def test_substantial_presence_with_de_minimis(self):
        # A 5-day March trip with a foreign tax home and closer connection is disregarded; residency starts June 1.
        r = f(presence=[("2025-03-01", "2025-03-05"), ("2025-06-01", "2025-12-31")], meets_substantial_presence=True,
              disregarded_periods=[("2025-03-01", "2025-03-05")])
        self.assertEqual((r["start"], r["end"], r["days_resident"], r["dual_status"]), (date(2025, 6, 1), date(2025, 12, 31), 214, True))
        # Without the claim the March 1 arrival starts it.
        self.assertEqual(f(presence=[("2025-03-01", "2025-03-05"), ("2025-06-01", "2025-12-31")],
                           meets_substantial_presence=True)["start"], date(2025, 3, 1))
        with self.assertRaisesRegex(ValueError, "at most 10 days"):
            f(presence=[("2025-03-01", "2025-03-11"), ("2025-06-01", "2025-12-31")], meets_substantial_presence=True,
              disregarded_periods=[("2025-03-01", "2025-03-11")])
        with self.assertRaisesRegex(ValueError, "whole"):
            f(presence=[("2025-03-01", "2025-03-05"), ("2025-06-01", "2025-12-31")], meets_substantial_presence=True,
              disregarded_periods=[("2025-03-01", "2025-03-03")])

    def test_green_card_and_both_tests(self):
        r = f(presence=[("2025-02-01", "2025-12-31")], green_card_from="2025-05-10")
        self.assertEqual(r["start"], date(2025, 5, 10))   # first day present as a lawful permanent resident
        r = f(presence=[("2025-02-01", "2025-12-31")], green_card_from="2025-05-10", meets_substantial_presence=True)
        self.assertEqual(r["start"], date(2025, 2, 1))    # both tests: the earlier day

    def test_termination(self):
        r = f(presence=[("2025-01-01", "2025-08-15")], meets_substantial_presence=True, resident_in_2024=True,
              closer_connection_after_departure=True)
        self.assertEqual((r["start"], r["end"]), (date(2025, 1, 1), date(2025, 8, 15)))   # the last day present
        # A short return visit after departure, disregarded, does not extend the termination date.
        r = f(presence=[("2025-01-01", "2025-08-15"), ("2025-11-01", "2025-11-04")], meets_substantial_presence=True,
              resident_in_2024=True, closer_connection_after_departure=True, disregarded_periods=[("2025-11-01", "2025-11-04")])
        self.assertEqual(r["end"], date(2025, 8, 15))
        # Both tests: the later of the first day no longer a resident alien and the last day present.
        r = f(presence=[("2025-01-01", "2025-05-31")], meets_substantial_presence=True, green_card_until="2025-07-01",
              resident_in_2024=True, closer_connection_after_departure=True)
        self.assertEqual(r["end"], date(2025, 7, 1))
        # Resident in 2026, or no closer connection: December 31.
        self.assertEqual(f(presence=[("2025-01-01", "2025-05-31")], meets_substantial_presence=True, resident_in_2024=True,
                           closer_connection_after_departure=True, resident_in_2026=True)["end"], date(2025, 12, 31))

    def test_not_resident_and_election(self):
        self.assertEqual(f(presence=[("2025-10-01", "2025-12-31")]), {"resident": False})
        r = f(presence=[("2025-10-01", "2025-12-31")], first_year_election_start="2025-10-01")
        self.assertEqual((r["start"], r["dual_status"]), (date(2025, 10, 1), True))


if __name__ == "__main__":
    unittest.main()
