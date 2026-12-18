"""Form 1120 Schedule J line 11c deferred LIFO recapture draft tests (synthetic amounts)."""
import unittest
from decimal import Decimal

from taxora.form1120_deferred_lifo import deferred_lifo_recapture


class DeferredLifoTests(unittest.TestCase):
    def test_hand_worked(self):
        # with 1,000,000 -> tax 210,000; without 800,000 -> tax 168,000; recapture tax 42,000; 75% = 31,500.
        r = deferred_lifo_recapture(taxable_income_with_recapture="1000000.00",
                                    taxable_income_without_recapture="800000.00",
                                    lifo_recapture_amount="200000.00")
        self.assertEqual(r["step3"], Decimal("42000.00"))
        self.assertEqual(r["line11c"], Decimal("31500.00"))

    def test_no_recapture_no_deferral(self):
        r = deferred_lifo_recapture(taxable_income_with_recapture="500000.00",
                                    taxable_income_without_recapture="500000.00",
                                    lifo_recapture_amount="0.00")
        self.assertEqual(r["line11c"], Decimal("0.00"))

    def test_loss_without_recapture_floors_tax_at_zero(self):
        r = deferred_lifo_recapture(taxable_income_with_recapture="100000.00",
                                    taxable_income_without_recapture="-50000.00",
                                    lifo_recapture_amount="150000.00")
        self.assertEqual(r["step2"], Decimal("0.00"))
        self.assertEqual(r["line11c"], Decimal("15750.00"))

    def test_blank_refused(self):
        with self.assertRaises(ValueError):
            deferred_lifo_recapture(taxable_income_with_recapture=None,
                                    taxable_income_without_recapture="1.00",
                                    lifo_recapture_amount="0.00")
