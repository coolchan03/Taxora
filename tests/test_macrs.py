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


PUBLISHED_TABLE_A1 = {
    3: ["33.33", "44.45", "14.81", "7.41"],
    5: ["20.00", "32.00", "19.20", "11.52", "11.52", "5.76"],
    7: ["14.29", "24.49", "17.49", "12.49", "8.93", "8.92", "8.93", "4.46"],
    10: ["10.00", "18.00", "14.40", "11.52", "9.22", "7.37", "6.55", "6.55", "6.56", "6.55", "3.28"],
    15: ["5.00", "9.50", "8.55", "7.70", "6.93", "6.23", "5.90", "5.90", "5.91", "5.90",
         "5.91", "5.90", "5.91", "5.90", "5.91", "2.95"],
    20: ["3.750", "7.219", "6.677", "6.177", "5.713", "5.285", "4.888", "4.522", "4.462",
         "4.461", "4.462", "4.461", "4.462", "4.461", "4.462", "4.461", "4.462", "4.461",
         "4.462", "4.461", "2.231"],
}


class MacrsPublishedTableTests(unittest.TestCase):
    def test_rates_match_irs_publication_946_table_a1_exactly(self):
        for period, published in PUBLISHED_TABLE_A1.items():
            with self.subTest(period=period):
                expected = tuple(Decimal(p) / Decimal(100) for p in published)
                self.assertEqual(macrs.rates(period), expected)


MID_QUARTER = ("mid_quarter_q1", "mid_quarter_q2", "mid_quarter_q3", "mid_quarter_q4")


class MacrsMidQuarterTests(unittest.TestCase):
    def test_every_mid_quarter_table_sums_to_one_with_period_plus_one_rows(self):
        for convention in MID_QUARTER:
            for period in (3, 5, 7, 10, 15, 20):
                with self.subTest(convention=convention, period=period):
                    table = macrs.rates(period, convention)
                    self.assertEqual(len(table), period + 1)
                    self.assertEqual(sum(table), Decimal(1))

    def test_pinned_first_year_rates_by_quarter_from_publication_946(self):
        # Table A-2 to A-5, first-year rates as printed.
        expected = {
            ("mid_quarter_q1", 7): "25.00",
            ("mid_quarter_q2", 3): "41.67",
            ("mid_quarter_q3", 10): "7.50",
            ("mid_quarter_q4", 5): "5.00",
        }
        for (convention, period), percent in expected.items():
            with self.subTest(convention=convention, period=period):
                self.assertEqual(macrs.rates(period, convention)[0], Decimal(percent) / Decimal(100))

    def test_mid_quarter_schedule_sums_to_basis(self):
        rows = macrs.schedule(Decimal("10000.00"), 7, "mid_quarter_q4")
        self.assertEqual(rows[0]["amount"], Decimal("357.00"))
        self.assertEqual(sum(r["amount"] for r in rows), Decimal("10000.00"))

    def test_unknown_convention_rejected(self):
        for bad in ("mid_month", "Half_Year", None):
            with self.subTest(bad=bad):
                with self.assertRaises(macrs.MacrsError):
                    macrs.rates(5, bad)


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
