"""Form 709 (2025) Schedule A Part 4 lines 1-3, 8-11 (taxora/form709_schedule_a_part4.py) and the
Part II tax from its line 11 (taxora/form709_tax.py). Synthetic values, checked by hand.

Sources: f709--2025.pdf Schedule A Part 4; i709--2025.pdf Annual Exclusion ($19,000 per donee,
present interests only) and the Table for Computing Gift Tax (10,000-20,000: 1,800 plus 20%).
"""
import unittest
from decimal import Decimal as D

from taxora.form709_schedule_a_part4 import schedule_a_part4
from taxora.form709_tax import gift_tax


def gift(donee, amount, interest="present", **flags):
    return {"donee": donee, "amount": amount, "interest": interest, **flags}


class Schedule709Part4Tests(unittest.TestCase):
    def test_hand_case_exclusions_future_interest_and_tax(self):
        # A: 25,000 present -> 19,000 excluded, 6,000 included.
        # B: 10,000 future -> nothing excluded.
        # C: 15,000 present -> fully excluded.
        # line 1 = 50,000; line 2 = 34,000; line 3 = line 11 = 16,000.
        gifts = [gift("A", "25000.00"), gift("B", "10000.00", "future"), gift("C", "15000.00")]
        r = schedule_a_part4(gifts=gifts, reviewed=True)
        self.assertEqual(r["1"], D("50000.00"))
        self.assertEqual(r["2"], D("34000.00"))
        self.assertEqual(r["3"], D("16000.00"))
        self.assertEqual(r["11"], D("16000.00"))
        self.assertEqual(r["by_donee"]["A"]["taxable_gifts"], D("6000.00"))

        # Part II: tentative tax on 16,000 = 1,800 + 20% x 6,000 = 3,000. The credit
        # (5,541,800) is larger, so nothing is payable.
        t = gift_tax(sched_a_line11_current_taxable=r["11"])
        self.assertEqual(t["4"], D("3000.00"))
        self.assertEqual(t["19"], D("0.00"))

    def test_same_donee_present_gifts_share_one_exclusion(self):
        # Two present gifts to A: 12,000 + 12,000 = 24,000; exclusion 19,000; taxable 5,000.
        r = schedule_a_part4(gifts=[gift("A", "12000.00"), gift("A", "12000.00")], reviewed=True)
        self.assertEqual(r["2"], D("19000.00"))
        self.assertEqual(r["3"], D("5000.00"))

    def test_refuses_unreviewed(self):
        with self.assertRaises(ValueError):
            schedule_a_part4(gifts=[gift("A", "1.00")], reviewed=False)

    def test_refuses_marital_and_charitable_and_split(self):
        for flag in ("spouse", "charitable", "marital", "split", "qtip", "gst"):
            with self.subTest(flag=flag):
                with self.assertRaises(ValueError):
                    schedule_a_part4(gifts=[gift("A", "100.00", **{flag: True})], reviewed=True)

    def test_refuses_gst_tax_on_line_10(self):
        with self.assertRaisesRegex(ValueError, "line 10"):
            schedule_a_part4(gifts=[gift("A", "100.00")], gst_tax_payable="1.00", reviewed=True)

    def test_refuses_no_gifts(self):
        with self.assertRaises(ValueError):
            schedule_a_part4(gifts=[], reviewed=True)

    def test_refuses_unstated_interest(self):
        with self.assertRaises(ValueError):
            schedule_a_part4(gifts=[gift("A", "100.00", interest=None)], reviewed=True)


if __name__ == "__main__":
    unittest.main()
