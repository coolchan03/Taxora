"""Form 4970 (2025) arithmetic cases; IRS values are reviewed input facts."""
import unittest
from decimal import Decimal

from taxora.form4970 import calculate


def fixture(**overrides):
    data = {
        "distribution": "12000", "pre_age21_exclusion": "0",
        "trust_tax": "300", "tax_exempt_interest": "600",
        "throwback_distributions": ["4000", "4000", "4000"],
        "taxable_income_by_year": {
            "2020": "10000", "2021": "20000", "2022": "30000",
            "2023": "40000", "2024": "50000",
        },
        "reviewed_tax_by_year": {
            "2021": {"tax_with_distribution": "5000", "tax_without_distribution": "3000",
                     "credit_adjustment": "100", "amt_adjustment": "0", "reviewed": True},
            "2022": {"tax_with_distribution": "7000", "tax_without_distribution": "5000",
                     "credit_adjustment": "0", "amt_adjustment": "50", "reviewed": True},
            "2023": {"tax_with_distribution": "9000", "tax_without_distribution": "7000",
                     "credit_adjustment": "0", "amt_adjustment": "0", "reviewed": True},
        },
        "reviewed": True,
    }
    data.update(overrides)
    return data


class Form4970Tests(unittest.TestCase):
    def test_hand_checked_lines_and_schedule_g_line8(self):
        out = calculate(**fixture())
        expected = {
            "1": Decimal("12000.00"), "2": Decimal("0.00"), "3": Decimal("12000.00"),
            "4": Decimal("300.00"), "5": Decimal("12300.00"), "6": Decimal("600.00"),
            "7": Decimal("11700.00"), "8": 3, "9": Decimal("4000.00"),
            "10": Decimal("1000.00"), "11": 3, "12": Decimal("3900.00"),
            "14": [Decimal("20000.00"), Decimal("30000.00"), Decimal("40000.00")],
            "15": [Decimal("3900.00")] * 3,
            "16": [Decimal("23900.00"), Decimal("33900.00"), Decimal("43900.00")],
            "19": [Decimal("2000.00")] * 3, "21": [Decimal("1900.00"), Decimal("2000.00"), Decimal("2000.00")],
            "23": [Decimal("1900.00"), Decimal("2050.00"), Decimal("2000.00")],
            "24": Decimal("5950.00"), "25": Decimal("1983.33"),
            "26": Decimal("5949.99"), "27": Decimal("300.00"), "28": Decimal("5649.99"),
        }
        self.assertEqual({k:out["lines"][k] for k in expected}, expected)
        self.assertEqual(out["schedule_g_line8_candidate"], Decimal("5649.99"))
        self.assertFalse(out["reviewed_for_filing"])

    def test_line11_excludes_years_below_line10_distribution(self):
        out = calculate(**fixture(throwback_distributions=["999", "4000", "4000"]))
        self.assertEqual(out["lines"]["11"], 2)
        self.assertEqual(out["lines"]["12"], Decimal("5850.00"))

    def test_fails_closed_for_bad_years_or_unreviewed_tax(self):
        with self.assertRaises(ValueError):
            calculate(**fixture(taxable_income_by_year={"2020": "1"}))
        q = fixture()
        q["reviewed_tax_by_year"]["2022"]["reviewed"] = False
        with self.assertRaises(ValueError):
            calculate(**q)

    def test_requires_at_least_one_throwback_year(self):
        with self.assertRaises(ValueError):
            calculate(**fixture(throwback_distributions=[]))


if __name__ == "__main__":
    unittest.main()
