import unittest
from decimal import Decimal
from taxora.tax_adjustments import TaxAdjustment, apply_tax_adjustments, AdjustmentError

BOOKS={"1000":Decimal("500.00"),"6000":Decimal("200.00")}

class TaxOnlyAdjustmentTests(unittest.TestCase):
    def test_tax_view_changes_and_books_do_not(self):
        adj=[TaxAdjustment("adj-1","6000","75.00","Tax depreciation over book")]
        tax=apply_tax_adjustments(BOOKS,adj)
        self.assertEqual(tax["6000"],Decimal("275.00"))
        self.assertEqual(BOOKS["6000"],Decimal("200.00"))  # book view never mutated
        self.assertEqual(tax["1000"],Decimal("500.00"))

    def test_adjustment_to_unknown_account_refused(self):
        with self.assertRaises(AdjustmentError):
            apply_tax_adjustments(BOOKS,[TaxAdjustment("adj-2","9999","1.00","x")])

    def test_duplicate_adjustment_id_refused(self):
        a=TaxAdjustment("dup","6000","1.00","x")
        with self.assertRaises(AdjustmentError):
            apply_tax_adjustments(BOOKS,[a,a])

    def test_adjustment_needs_description(self):
        with self.assertRaises(AdjustmentError):
            apply_tax_adjustments(BOOKS,[TaxAdjustment("adj-3","6000","1.00","")])

if __name__=="__main__":
    unittest.main()
