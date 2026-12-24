"""Form 1065 penalty estimates (synthetic)."""
import datetime
import unittest

from taxora.form1065_penalties import failure_to_furnish, late_filing, months_late
from taxora.individual_payroll import WorkpaperError

D = datetime.date


class Penalties(unittest.TestCase):
    def test_late_filing(self):
        self.assertEqual(months_late(D(2026, 9, 15), D(2026, 9, 15)), 0)
        self.assertEqual(months_late(D(2026, 9, 15), D(2026, 9, 16)), 1)
        self.assertEqual(months_late(D(2026, 9, 15), D(2026, 11, 15)), 2)
        self.assertEqual(months_late(D(2026, 9, 15), D(2026, 11, 16)), 3)
        r = late_filing(tax_year=2025, due_date_with_extensions=D(2026, 3, 16), filed_on=D(2026, 5, 1),
                        partners_during_year=4)
        self.assertEqual((r["months"], r["penalty"]), (2, "2040.00"))
        r = late_filing(tax_year=2025, due_date_with_extensions=D(2026, 3, 16), filed_on=D(2028, 1, 1),
                        partners_during_year=3)
        self.assertEqual((r["months"], r["penalty"]), (12, "9180.00"))

    def test_furnish(self):
        r = failure_to_furnish(tax_year=2025, statements=3, intentional=False, gross_receipts_over_5_million=False)
        self.assertEqual(r["penalty"], "1020.00")
        r = failure_to_furnish(tax_year=2025, statements=5000, intentional=False, gross_receipts_over_5_million=False)
        self.assertEqual(r["penalty"], "1366000.00")
        r = failure_to_furnish(tax_year=2025, statements=2, intentional=True, gross_receipts_over_5_million=True,
                               items_reported=["50000.00", "100.00"])
        self.assertEqual(r["penalty"], "5680.00")
        r = failure_to_furnish(tax_year=2025, statements=2, intentional=True, gross_receipts_over_5_million=True,
                               items_reported=["100.00", "0"])
        self.assertEqual(r["penalty"], "1360.00")

    def test_2024_amounts(self):
        # i1065 (2024), Penalties: $245 a partner-month; $330 a statement, $660 intentional; caps $3,987,000
        # and $1,329,000.
        r = late_filing(tax_year=2024, due_date_with_extensions=D(2025, 3, 17), filed_on=D(2025, 5, 1),
                        partners_during_year=4)
        self.assertEqual((r["months"], r["penalty"]), (2, "1960.00"))
        self.assertIn("(2024)", r["source"])
        r = failure_to_furnish(tax_year=2024, statements=3, intentional=False, gross_receipts_over_5_million=False)
        self.assertEqual(r["penalty"], "990.00")
        r = failure_to_furnish(tax_year=2024, statements=5000, intentional=False, gross_receipts_over_5_million=False)
        self.assertEqual(r["penalty"], "1329000.00")
        r = failure_to_furnish(tax_year=2024, statements=20000, intentional=False, gross_receipts_over_5_million=True)
        self.assertEqual(r["penalty"], "3987000.00")
        r = failure_to_furnish(tax_year=2024, statements=2, intentional=True, gross_receipts_over_5_million=True,
                               items_reported=["50000.00", "100.00"])
        self.assertEqual(r["penalty"], "5660.00")

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            late_filing(tax_year=2023, due_date_with_extensions=D(2024, 3, 15), filed_on=D(2024, 4, 1),
                        partners_during_year=2)
        with self.assertRaises(WorkpaperError):
            late_filing(tax_year=2025, due_date_with_extensions=D(2026, 3, 16), filed_on=D(2026, 4, 1),
                        partners_during_year=1)
        with self.assertRaises(WorkpaperError):
            failure_to_furnish(tax_year=2025, statements=1, intentional=True, gross_receipts_over_5_million=True)
        with self.assertRaises(WorkpaperError):
            failure_to_furnish(tax_year=2025, statements=1, intentional=False, gross_receipts_over_5_million=True,
                               items_reported="1.00")


if __name__ == "__main__":
    unittest.main()
