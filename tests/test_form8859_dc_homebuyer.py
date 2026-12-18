import unittest
from decimal import Decimal as D

from taxora.form8859_dc_homebuyer import dc_homebuyer_credit


def run(**kw):
    base = dict(carryforward_from_2024="3000", tax_before_credits="5000", other_credits_total="1500", reviewed=True)
    base.update(kw)
    return dc_homebuyer_credit(**base)


class Form8859Tests(unittest.TestCase):
    def test_limit_binds(self):
        r = run(tax_before_credits="2000")  # limit 500
        self.assertEqual(r["line2"], D("500.00"))
        self.assertEqual(r["line3"], D("500.00"))
        self.assertEqual(r["line4"], D("2500.00"))

    def test_full_credit_used(self):
        r = run()  # limit 3500 >= 3000
        self.assertEqual(r["line3"], D("3000.00"))
        self.assertEqual(r["line4"], D("0.00"))

    def test_credits_exceed_tax(self):
        r = run(other_credits_total="6000")
        self.assertEqual(r["line2"], D("0.00"))
        self.assertEqual(r["line3"], D("0.00"))
        self.assertEqual(r["line4"], D("3000.00"))

    def test_refusals(self):
        for kw in (dict(carryforward_from_2024="-1"), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
