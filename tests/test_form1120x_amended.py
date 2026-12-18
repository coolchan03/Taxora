import unittest
from decimal import Decimal as D

from taxora.form1120x_amended import amend

BASE = {"1": "1000000", "2": "800000", "4": "42000", "5a": "0", "5b": "40000", "5c": "0", "5e": "0", "5f": "0", "5g": "0"}


def run(**kw):
    corrected = dict(BASE, **kw.pop("c", {}))
    base = dict(original=dict(BASE), corrected=corrected, paid_with_original_line6="0", reviewed=True)
    base.update(kw)
    return amend(**base)


class Form1120XTests(unittest.TestCase):
    def test_tax_due_after_added_income(self):
        r = run(c={"1": "1100000", "4": "63000"}, paid_with_original_line6="2000")
        self.assertEqual(r["columns"]["3"]["c"], D("300000.00"))
        self.assertEqual(r["columns"]["3"]["b"], D("100000.00"))
        self.assertEqual(r["line7"], D("42000.00"))
        self.assertEqual(r["line10"], D("21000.00"))
        self.assertEqual(r["line11"], D("0.00"))

    def test_overpayment_must_be_allocated(self):
        r = run(c={"4": "30000"}, credited_to_estimated="4000", refunded="6000")
        self.assertEqual(r["line11"], D("10000.00"))
        with self.assertRaises(ValueError):
            run(c={"4": "30000"}, refunded="8000")

    def test_prior_overpayment_reduces_line9(self):
        r = run(c={"4": "30000"}, prior_overpayment_line8="2000", refunded="8000")
        self.assertEqual(r["line9"], D("38000.00"))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            run(reviewed=False)
        with self.assertRaises(ValueError):
            amend(original={"1": "1"}, corrected=BASE, reviewed=True)
        with self.assertRaises(ValueError):
            run(prior_overpayment_line8="99999999")
        with self.assertRaises(ValueError):
            run(c={"5b": "-1"})


if __name__ == "__main__":
    unittest.main()
