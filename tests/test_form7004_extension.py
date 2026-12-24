import unittest
from datetime import date
from decimal import Decimal as D

from taxora.form7004_extension import due_dates, request

YE = date(2025, 12, 31)


class Form7004Tests(unittest.TestCase):
    def test_calendar_2025_dates(self):
        self.assertEqual(due_dates("1065", YE), (date(2026, 3, 16), date(2026, 9, 15)))   # March 15, 2026 is a Sunday
        self.assertEqual(due_dates("1120-S", YE), (date(2026, 3, 16), date(2026, 9, 15)))
        self.assertEqual(due_dates("1120", YE), (date(2026, 4, 15), date(2026, 10, 15)))
        self.assertEqual(due_dates("1041", YE), (date(2026, 4, 15), date(2026, 9, 30)))

    def test_fiscal_year_dates(self):
        # year ending September 30, 2025: 1065 due December 15, 2025 (3rd month); extended six months to June 15, 2026
        self.assertEqual(due_dates("1065", date(2025, 9, 30)), (date(2025, 12, 15), date(2026, 6, 15)))

    def test_balance_due(self):
        r = request(form="1120", year_end=YE, tax_estimate="50000", payments="35000", reviewed=True)
        self.assertEqual(r["line8"], D("15000.00"))
        r = request(form="1120", year_end=YE, tax_estimate="100", payments="500", reviewed=True)
        self.assertEqual(r["line8"], D("0.00"))

    def test_refusals(self):
        for call in (lambda: due_dates("990", YE), lambda: due_dates("1120", date(2025, 6, 30)),
                     lambda: due_dates("1065", date(2025, 12, 30)),
                     lambda: request(form="1065", year_end=YE, foreign_or_books_outside_us=True, reviewed=True),
                     lambda: request(form="1065", year_end=YE, reviewed=False),
                     lambda: request(form="1065", year_end=YE, tax_estimate="-1", reviewed=True)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
