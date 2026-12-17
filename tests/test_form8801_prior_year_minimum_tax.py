import unittest
from decimal import Decimal as D

from taxora.form8801_prior_year_minimum_tax import credit


def run(**kw):
    base = dict(status_2024="single", line1="0", line2="0", line3="0", line12="0", line14="0", line16="5000",
                line19="0", line20="0", line22="20000", line23="12000", reviewed=True)
    base.update(kw)
    return credit(**base)


class Form8801Tests(unittest.TestCase):
    def test_no_exclusion_items_uses_prior_deferral_credit(self):
        r = run()
        self.assertEqual(r["line15"], D("0.00"))
        self.assertEqual(r["line21"], D("5000.00"))
        self.assertEqual(r["line24"], D("8000.00"))
        self.assertEqual(r["line25"], D("5000.00"))
        self.assertEqual(r["line26"], D("0.00"))

    def test_limit_by_regular_tax_over_tentative_minimum(self):
        r = run(line22="14000", line23="12000")
        self.assertEqual(r["line24"], D("2000.00"))
        self.assertEqual(r["line25"], D("2000.00"))
        self.assertEqual(r["line26"], D("3000.00"))

    def test_exclusion_items_reduce_credit(self):
        # line 4 = 100,000; single: line 5 85,700, line 7 = 0, line 9 = 85,700, line 10 = 14,300, line 11 = 3,718
        r = run(line1="100000", line14="1000")
        self.assertEqual(r["line10"], D("14300.00"))
        self.assertEqual(r["line11"], D("3718.00"))
        self.assertEqual(r["line15"], D("2718.00"))
        self.assertEqual(r["line18"], D("2282.00"))

    def test_high_rate_branch(self):
        # single, line 1 = 1,000,000: line 7 = 390,650; line 8 = 97,662.50; line 9 = 0 (5 - 8 negative);
        # line 10 = 1,000,000; 28% x 1,000,000 - 4,652 = 275,348
        r = run(line1="1000000", line16="400000", line22="900000", line23="0")
        self.assertEqual(r["line9"], D("0.00"))
        self.assertEqual(r["line11"], D("275348.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(part3_required=True), dict(status_2024="x"), dict(form_1040nr=True),
                   dict(status_2024="mfs", line1="900000"), dict(line16="0"), dict(line3="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
