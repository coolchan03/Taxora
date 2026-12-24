"""Schedule D (Form 1041) 2025 Unrecaptured Section 1250 worksheet (line 18b) and 28% Rate Gain
Worksheet (line 18c) (taxora/form1041_rate_gain_worksheets.py). Synthetic values, checked by hand.

Sources: i1041sd--2025.pdf worksheets; f1041sd--2025.pdf Schedule D lines 18b and 18c.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_rate_gain_worksheets import rate_28_gain, unrecaptured_1250

U_BASE = {"1": "10000.00", "2": "4000.00", "4": "0", "5": "2000.00", "8": "0", "10": "0",
          "11": "0", "12": "0", "14": "0", "15": "0", "16": "0", "gain_4797_7": "12000.00"}


def u(**kw):
    e = dict(U_BASE)
    e.update(kw)
    return unrecaptured_1250(entries=e, reviewed=True)


class UnrecapturedSection1250Tests(unittest.TestCase):
    def test_hand_case_no_losses(self):
        # line 3 = 10,000 - 4,000 = 6,000; line 6 = 6,000 + 0 + 2,000 = 8,000;
        # line 7 = min(8,000, 12,000) = 8,000; line 18 = 8,000.
        r = u()
        self.assertEqual(r["6"], D("8000.00"))
        self.assertEqual(r["7"], D("8000.00"))
        self.assertEqual(r["18"], D("8000.00"))

    def test_losses_reduce_line_18(self):
        # line 17 = 1,000 (Schedule D line 7 loss) + 500 (carryover) = 1,500;
        # line 18 = 8,000 - 1,500 = 6,500.
        r = u(**{"15": "1000.00", "16": "500.00"})
        self.assertEqual(r["17"], D("1500.00"))
        self.assertEqual(r["18"], D("6500.00"))

    def test_gain_limit_from_form_4797(self):
        # Form 4797 line 7 gain of 5,000 caps line 7 at 5,000.
        r = u(gain_4797_7="5000.00")
        self.assertEqual(r["7"], D("5000.00"))

    def test_refuses_negative_magnitude(self):
        with self.assertRaises(ValueError):
            u(**{"5": "-1.00"})

    def test_refuses_missing_entry(self):
        e = dict(U_BASE)
        del e["14"]
        with self.assertRaisesRegex(ValueError, "14"):
            unrecaptured_1250(entries=e, reviewed=True)

    def test_refuses_line_2_above_line_1(self):
        with self.assertRaisesRegex(ValueError, "line 2"):
            u(**{"2": "10001.00"})

    def test_refuses_unreviewed(self):
        with self.assertRaises(ValueError):
            unrecaptured_1250(entries=dict(U_BASE), reviewed=False)


class Rate28Tests(unittest.TestCase):
    R_BASE = {"1": "3000.00", "2": "0", "3": "0", "4": "1000.00", "5": "500.00", "6": "0"}

    def test_hand_case(self):
        # 3,000 + 1,000 - 500 - 0 = 3,500 on line 7.
        r = rate_28_gain(entries=self.R_BASE, reviewed=True)
        self.assertEqual(r["7"], D("3500.00"))

    def test_signed_line_1_loss_floors_at_zero(self):
        r = rate_28_gain(entries={**self.R_BASE, "1": "-4000.00", "4": "0", "5": "0"},
                         reviewed=True)
        self.assertEqual(r["7"], D("0.00"))

    def test_refuses_negative_magnitude_line_5(self):
        with self.assertRaises(ValueError):
            rate_28_gain(entries={**self.R_BASE, "5": "-1.00"}, reviewed=True)

    def test_refuses_unreviewed(self):
        with self.assertRaises(ValueError):
            rate_28_gain(entries=self.R_BASE, reviewed=False)


if __name__ == "__main__":
    unittest.main()
