"""Business return due dates checked against the IRS Form 7004 Due Dates chart, PY2025."""
import datetime
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.return_due_dates import due_dates, legal_holidays, next_business_day

D = datetime.date


def orig(form, y, m, d, begins=None):
    return due_dates(form, D(y, m, d), begins or D(y - 1, m, d) + datetime.timedelta(days=1))["original_due_date"]


class DueDates(unittest.TestCase):
    def test_chart_rows_1065(self):
        rows = {(2024, 11, 30): "2025-02-18", (2024, 12, 31): "2025-03-17", (2025, 3, 31): "2025-06-16",
                (2025, 8, 31): "2025-11-17", (2025, 11, 30): "2026-02-17", (2025, 12, 31): "2026-03-16",
                (2025, 4, 30): "2025-07-15"}
        for (y, m, d), want in rows.items():
            self.assertEqual(orig("1065", y, m, d), want, (y, m))

    def test_chart_rows_1120_series_and_1041(self):
        rows = {(2024, 10, 31): "2025-02-18", (2024, 12, 31): "2025-04-15", (2025, 2, 28): "2025-06-16",
                (2025, 6, 30): "2025-09-15", (2025, 7, 31): "2025-11-17", (2025, 10, 31): "2026-02-17",
                (2025, 12, 31): "2026-04-15"}
        for (y, m, d), want in rows.items():
            self.assertEqual(orig("1120-H", y, m, d), want, (y, m))
        self.assertEqual(orig("1041", 2025, 6, 30), "2025-10-15")
        self.assertEqual(orig("1041", 2025, 2, 28), "2025-06-16")

    def test_extensions(self):
        r = due_dates("1065", D(2025, 12, 31), D(2025, 1, 1))
        self.assertEqual((r["extended_due_date"], r["extension_months"]), ("2026-09-15", "6"))
        r = due_dates("1120-H", D(2025, 6, 30), D(2024, 7, 1))
        self.assertEqual((r["original_due_date"], r["extended_due_date"], r["extension_months"]),
                         ("2025-09-15", "2026-04-15", "7"))
        r = due_dates("1120", D(2027, 6, 30), D(2026, 7, 1))
        self.assertEqual((r["original_due_date"], r["extension_months"]), ("2027-10-15", "6"))
        r = due_dates("1041", D(2025, 12, 31), D(2025, 1, 1))
        self.assertEqual(r["extended_due_date"], "2026-09-30")
        r = due_dates("1120-H", D(2025, 6, 20), D(2025, 1, 1))
        self.assertEqual(r["original_due_date"], "2025-09-15")
        self.assertTrue(any("June 30" in n for n in r["notes"]))

    def test_holidays_and_refusals(self):
        self.assertIn(D(2025, 1, 20), legal_holidays(2025))   # MLK Day and Inauguration Day
        self.assertIn(D(2027, 4, 16), legal_holidays(2027))   # DC Emancipation Day, a Friday
        self.assertEqual(next_business_day(D(2028, 4, 15)), D(2028, 4, 18))  # Sat; Mon Apr 17 observed
        for args in (("990", D(2025, 12, 31), D(2025, 1, 1)), ("1065", D(2025, 12, 31), D(2026, 1, 1))):
            with self.assertRaises(WorkpaperError):
                due_dates(*args)


if __name__ == "__main__":
    unittest.main()
