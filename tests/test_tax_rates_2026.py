import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.tax_rates_2026 import (HTML_SHA256, SOURCE, TABLE, TABLE_SHA256, WORKSHEET, regular_tax,
                                   regular_tax_details, tax_from_dollars, validate_table)


class TaxRates2026Tests(unittest.TestCase):
    def test_worksheet_examples_and_statuses(self):
        self.assertEqual(tax_from_dollars("100000", "single"), 1_671_200)
        self.assertEqual(tax_from_dollars("100000", "mfj"), 1_150_400)
        self.assertEqual(tax_from_dollars("100000", "qss"), 1_150_400)
        self.assertEqual(tax_from_dollars("100000", "mfs"), 1_671_200)
        self.assertEqual(tax_from_dollars("100000", "hoh"), 1_490_100)

    def test_tax_table_2026_example_and_low_income_ranges(self):
        self.assertEqual(regular_tax(2_530_000, "mfj"), 254_300)
        self.assertEqual(regular_tax(9_999_999, "single"), 1_670_700)
        self.assertEqual(regular_tax(10_000_000, "single"), 1_671_200)
        detail = regular_tax_details(2_530_000, "qss")
        self.assertEqual(detail["method"], "irs_tax_table")
        self.assertEqual(detail["filing_status_column"], "mfj")
        self.assertEqual(detail["table_range_dollars"], [25300, 25350])

    def test_published_table_is_hash_pinned_complete_and_contiguous(self):
        self.assertEqual(len(TABLE), 2062)
        self.assertEqual(SOURCE, "https://www.irs.gov/publications/p1040")
        self.assertEqual(HTML_SHA256, "00fc648fb54b536b40f3413e5561886ff6d9cc30d2fd6cd6b3b8cb20ac26452c")
        self.assertEqual(TABLE_SHA256, "2dcf1f4fddf4886b18f2946792af6d8f312acd26f05432df8ce25644f70fb45d")
        self.assertTrue(validate_table())

    def test_bracket_boundary_is_continuous_to_cent(self):
        for status, rows in WORKSHEET.items():
            first_upper = rows[0][0] * 100
            at_edge = regular_tax(first_upper, status)
            next_cent = regular_tax(first_upper + 100, status)
            self.assertGreaterEqual(next_cent, at_edge)
            self.assertLessEqual(next_cent - at_edge, 37)

    def test_rejects_invalid_status_or_amount(self):
        for income, status in ((-1, "single"),
                               (10_000_000, "unsupported"), (10_000_001, "single")):
            with self.subTest(income=income, status=status):
                with self.assertRaises(WorkpaperError):
                    regular_tax(income, status)

    def test_rejects_non_integer_dollar_taxable_income(self):
        with self.assertRaises(WorkpaperError):
            regular_tax(10_000_001, "single")


if __name__ == "__main__":
    unittest.main()
