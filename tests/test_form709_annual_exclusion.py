"""Form 709 annual exclusion by donee. Synthetic amounts only.

Source: references/federal/irs/2025/i709--2025.pdf (annual gift exclusion $19,000 for 2025;
future-interest gifts not excluded).
"""
import unittest
from decimal import Decimal

from taxora.form709_annual_exclusion import excluded_by_donee


class AnnualExclusionTests(unittest.TestCase):
    def test_present_interest_excluded_up_to_19000_per_donee(self):
        out = excluded_by_donee([
            {"donee": "A", "amount": "15000", "interest": "present"},
            {"donee": "A", "amount": "10000", "interest": "present"},
            {"donee": "B", "amount": "5000", "interest": "present"},
        ])
        self.assertEqual(out["A"]["excluded"], Decimal("19000.00"))
        self.assertEqual(out["A"]["taxable_gifts"], Decimal("6000.00"))
        self.assertEqual(out["B"]["taxable_gifts"], Decimal("0.00"))

    def test_future_interest_not_excluded(self):
        out = excluded_by_donee([{"donee": "A", "amount": "5000", "interest": "future"}])
        self.assertEqual(out["A"]["excluded"], Decimal("0.00"))
        self.assertEqual(out["A"]["taxable_gifts"], Decimal("5000.00"))

    def test_spouse_gift_refused(self):
        with self.assertRaises(ValueError):
            excluded_by_donee([{"donee": "S", "amount": "1", "interest": "present", "spouse": True}])

    def test_missing_interest_refused(self):
        with self.assertRaises(ValueError):
            excluded_by_donee([{"donee": "A", "amount": "1"}])


if __name__ == "__main__":
    unittest.main()
