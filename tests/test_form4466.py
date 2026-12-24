"""Form 4466 (Rev. December 2025) quick refund (taxora/form4466.py), hand-worked from i4466--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form4466 import excessive_amount, form4466


class Form4466Tests(unittest.TestCase):
    def test_eligible(self):
        # Paid 100,000 + 20,000 credit from last year = 120,000; total tax 95,000 of which 5,000 PHC tax,
        # 1,000 fuel credit: line 7 = 89,000; 8a = 31,000 >= 8,900 and >= 500.
        r = form4466(return_type="1120", line1="100000", line2="20000", line4="95000", line5a="5000",
                     line5b="1000", reviewed=True)
        self.assertEqual((r["3"], r["6"], r["7"], r["8a"], r["eligible"]),
                         (D("120000.00"), D("6000.00"), D("89000.00"), D("31000.00"), True))

    def test_thresholds(self):
        # 10%: 8a of 9,999 against line 7 of 100,000 fails; 10,000 passes.
        self.assertFalse(form4466(return_type="1120", line1="109999", line4="100000", reviewed=True)["eligible"])
        self.assertTrue(form4466(return_type="1120", line1="110000", line4="100000", reviewed=True)["eligible"])
        # $500: 499 fails even though it is far over 10% of line 7 (1,000).
        r = form4466(return_type="other", other_form="990-T", line1="1499", line4="1000", reviewed=True)
        self.assertEqual((r["eligible"], r["8a"], r["overpayment"]), (False, None, D("499.00")))

    def test_excessive_amount(self):
        # Refund 30,000 of 120,000 paid; return shows 100,000: excess 100,000 - 90,000 = 10,000.
        self.assertEqual(excessive_amount(refund_or_credit="30000", liability_on_return="100000",
                                          estimated_tax_paid="120000"), D("10000.00"))
        self.assertEqual(excessive_amount(refund_or_credit="30000", liability_on_return="80000",
                                          estimated_tax_paid="120000"), D("0.00"))
        self.assertEqual(excessive_amount(refund_or_credit="30000", liability_on_return="200000",
                                          estimated_tax_paid="120000"), D("30000.00"))

    def test_refusals(self):
        for kw in ({"return_type": "1065", "line1": "1", "line4": "1"},
                   {"return_type": "other", "line1": "1", "line4": "1"},
                   {"return_type": "1120", "line1": "1", "line4": "1", "line5a": "2"}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                form4466(reviewed=True, **kw)


if __name__ == "__main__":
    unittest.main()
