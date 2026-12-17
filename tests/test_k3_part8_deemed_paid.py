"""K-3 Part VIII deemed paid (taxora/k3_part8_deemed_paid.py); both IRS examples."""
import unittest
from decimal import Decimal as D

from taxora.k3_part8_deemed_paid import deemed_paid


def run(**kw):
    a = dict(column6_net_income="100", column7_taxes_usd="20", column8a_inclusion="50", reviewed=True)
    a.update(kw)
    return deemed_paid(**a)


class DeemedPaidTests(unittest.TestCase):
    def test_k3_example_7(self):
        r = run()
        self.assertEqual((r["column9"], r["column10"]), (D("0.5"), D("10.00")))

    def test_form_1118_example_1(self):
        r = run(column6_net_income="1000000", column7_taxes_usd="50000", column8a_inclusion="800000")
        self.assertEqual((r["column9"], r["column10"]), (D("0.8"), D("40000.00")))

    def test_inexact_ratio_needs_entered_column9(self):
        with self.assertRaisesRegex(ValueError, "enter the column 9"):
            run(column6_net_income="300", column8a_inclusion="100")
        r = run(column6_net_income="300", column8a_inclusion="100", column7_taxes_usd="90", column9_entered="0.333")
        self.assertEqual(r["column10"], D("29.97"))
        with self.assertRaisesRegex(ValueError, "doesn't match"):
            run(column6_net_income="300", column8a_inclusion="100", column9_entered="0.4")

    def test_refusals(self):
        with self.assertRaises(ValueError):
            run(column6_net_income="0")
        with self.assertRaises(ValueError):
            run(column8a_inclusion="101")
        with self.assertRaises(ValueError):
            run(column7_taxes_usd="-1")
        with self.assertRaises(ValueError):
            run(reviewed=False)


if __name__ == "__main__":
    unittest.main()
