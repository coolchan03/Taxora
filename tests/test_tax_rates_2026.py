import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.tax_rates_2026 import WORKSHEET, regular_tax, tax_from_dollars


class TaxRates2026Tests(unittest.TestCase):
    def test_worksheet_examples_and_statuses(self):
        self.assertEqual(tax_from_dollars("100000", "single"), 1_671_200)
        self.assertEqual(tax_from_dollars("100000", "mfj"), 1_150_400)
        self.assertEqual(tax_from_dollars("100000", "qss"), 1_150_400)
        self.assertEqual(tax_from_dollars("100000", "mfs"), 1_671_200)
        self.assertEqual(tax_from_dollars("100000", "hoh"), 1_490_100)

    def test_bracket_boundary_is_continuous_to_cent(self):
        for status, rows in WORKSHEET.items():
            first_upper = rows[0][0] * 100
            at_edge = regular_tax(first_upper, status)
            next_cent = regular_tax(first_upper + 100, status)
            self.assertGreaterEqual(next_cent, at_edge)
            self.assertLessEqual(next_cent - at_edge, 37)

    def test_rejects_tax_table_range_and_invalid_status_or_amount(self):
        for income, status in ((9_999_999, "single"), (-1, "single"),
                               (10_000_000, "unsupported"), (10_000_001, "single")):
            with self.subTest(income=income, status=status):
                with self.assertRaises(WorkpaperError):
                    regular_tax(income, status)

    def test_rejects_non_integer_dollar_taxable_income(self):
        with self.assertRaises(WorkpaperError):
            regular_tax(10_000_001, "single")


if __name__ == "__main__":
    unittest.main()
