import unittest
from decimal import Decimal

from taxora import macrs


class MacrsTableTests(unittest.TestCase):
    def test_every_table_sums_to_exactly_one(self):
        for period in (3, 5, 7, 10, 15, 20):
            with self.subTest(period=period):
                self.assertEqual(sum(macrs.rates(period)), Decimal(1))

    def test_row_counts_match_half_year_convention(self):
        for period in (3, 5, 7, 10, 15, 20):
            with self.subTest(period=period):
                self.assertEqual(len(macrs.rates(period)), period + 1)

    def test_unsupported_period_rejected(self):
        for bad in (4, 27.5, "5", True):
            with self.subTest(bad=bad):
                with self.assertRaises(macrs.MacrsError):
                    macrs.rates(bad)


class MacrsScheduleTests(unittest.TestCase):
    def test_seven_year_first_year_known_amount(self):
        rows = macrs.schedule(Decimal("10000.00"), 7)
        self.assertEqual(rows[0]["amount"], Decimal("1429.00"))
        self.assertEqual(rows[1]["amount"], Decimal("2449.00"))
        self.assertEqual(rows[-1]["recovery_year"], 8)

    def test_schedule_sums_exactly_to_basis(self):
        for period in (3, 5, 7, 10, 15, 20):
            for basis in (Decimal("0.00"), Decimal("1.01"), Decimal("12345.67"), Decimal("999999.99")):
                with self.subTest(period=period, basis=basis):
                    total = sum(r["amount"] for r in macrs.schedule(basis, period))
                    self.assertEqual(total, basis.quantize(Decimal("0.01")))

    def test_rounding_difference_lands_in_final_year(self):
        rows = macrs.schedule(Decimal("1.01"), 3)
        self.assertEqual(sum(r["amount"] for r in rows), Decimal("1.01"))
        self.assertEqual(rows[0]["amount"], Decimal("0.34"))

    def test_invalid_basis_rejected(self):
        for bad in (Decimal("-1.00"), Decimal("NaN"), 100.0):
            with self.subTest(bad=bad):
                with self.assertRaises(macrs.MacrsError):
                    macrs.schedule(bad, 5)


if __name__ == "__main__":
    unittest.main()
