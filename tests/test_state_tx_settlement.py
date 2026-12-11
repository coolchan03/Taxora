"""Texas items 27-35 settlement (state item 1 draft). Source: 05-914.pdf item 28 and item 32-35 instructions."""
import unittest
from taxora.state_tx_franchise import settle_items, TxFranchiseError


class TxSettle(unittest.TestCase):
    def test_tax_due_and_credits(self):
        # item 27 = 10,000; rate 0.75% -> item 31 = 75.00; item 32 credits 20.00 -> item 33 = 55.00; item 35 = 55.00.
        r = settle_items(item27="10000.00", rate="0.0075", item32_credits="20.00")
        self.assertEqual((r["item31"], r["item33"], r["item35"]), ("75.00", "55.00", "55.00"))

    def test_deduction_cannot_reduce_margin_below_zero(self):
        # item 28 requested 12,000 against item 27 = 10,000 -> item 28 = 10,000; item 29 = 0; item 31 = 0.00.
        r = settle_items(item27="10000.00", rate="0.0075", item28_deductions="12000.00")
        self.assertEqual((r["item28"], r["item29"], r["item31"]), ("10000.00", "0.00", "0.00"))

    def test_credits_larger_than_tax_floor_at_zero(self):
        r = settle_items(item27="10000.00", rate="0.0075", item32_credits="500.00")
        self.assertEqual(r["item33"], "0.00")

    def test_discount_refused(self):
        with self.assertRaises(TxFranchiseError):
            settle_items(item27="10000.00", rate="0.0075", item34_discount="1.00")

    def test_negative_inputs_refused(self):
        with self.assertRaises(TxFranchiseError):
            settle_items(item27="-1.00", rate="0.0075")


if __name__ == "__main__":
    unittest.main()
