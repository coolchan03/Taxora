"""Form 1120-S penalty estimates (taxora/form1120s_penalties.py), 2024 and 2025 (synthetic, hand-checked).

Sources: i1120s (2025) and (2024), Penalties; 26 U.S.C. 6651(c)(1).
"""
import datetime
import unittest

from taxora.form1120s_penalties import failure_to_furnish, late_filing_and_payment
from taxora.individual_payroll import WorkpaperError

D = datetime.date


class Penalties1120S(unittest.TestCase):
    def test_late_filing_and_payment_2025(self):
        # Due and filed 3/16/2026 -> 5/1/2026: 2 months. 2 shareholders x 2 x $255 = 1,020. Unpaid 10,000:
        # 5% x 2 = 1,000 less the 1/2% x 2 = 100 late-payment addition for the same months = 900.
        r = late_filing_and_payment(tax_year=2025, due_date=D(2026, 3, 16), extended_due_date=D(2026, 3, 16),
                                    filed_on=D(2026, 5, 1), paid_on=D(2026, 5, 1), unpaid_tax="10000.00",
                                    shareholders_during_year=2)
        self.assertEqual((r["per_shareholder_penalty"], r["late_filing_on_unpaid_tax"], r["late_payment"], r["total"]),
                         ("1020.00", "900.00", "100.00", "2020.00"))

    def test_minimum_after_60_days_2024(self):
        # 2024 return due 3/17/2025, filed 7/20/2025 (5 months, over 60 days), 1 shareholder: 5 x $245 = 1,225.
        # Unpaid 100.00 paid with the return: 25% = 25.00 less 2.50 = 22.50, raised to the smaller of the tax
        # (100.00) or $510 = 100.00. Late payment 1/2% x 5 = 2.50.
        r = late_filing_and_payment(tax_year=2024, due_date=D(2025, 3, 17), extended_due_date=D(2025, 3, 17),
                                    filed_on=D(2025, 7, 20), paid_on=D(2025, 7, 20), unpaid_tax="100.00",
                                    shareholders_during_year=1)
        self.assertEqual((r["months_late_filing"], r["per_shareholder_penalty"], r["late_filing_on_unpaid_tax"],
                          r["late_payment"]), (5, "1225.00", "100.00", "2.50"))
        self.assertIn("(2024)", r["source"])

    def test_extension_on_time_no_tax(self):
        r = late_filing_and_payment(tax_year=2024, due_date=D(2025, 3, 17), extended_due_date=D(2025, 9, 15),
                                    filed_on=D(2025, 9, 10), paid_on=None, unpaid_tax="0", shareholders_during_year=3)
        self.assertEqual(r["total"], "0.00")

    def test_furnish(self):
        self.assertEqual(failure_to_furnish(tax_year=2025, statements=3, intentional=False)["penalty"], "1020.00")
        self.assertEqual(failure_to_furnish(tax_year=2024, statements=3, intentional=False)["penalty"], "990.00")
        r = failure_to_furnish(tax_year=2024, statements=2, intentional=True, items_reported=["50000.00", "100.00"])
        self.assertEqual(r["penalty"], "5660.00")     # 5,000 + 660

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            failure_to_furnish(tax_year=2023, statements=1, intentional=False)
        with self.assertRaises(WorkpaperError):
            late_filing_and_payment(tax_year=2025, due_date=D(2026, 3, 16), extended_due_date=D(2026, 3, 16),
                                    filed_on=D(2026, 4, 1), paid_on=None, unpaid_tax="5.00", shareholders_during_year=1)


if __name__ == "__main__":
    unittest.main()
