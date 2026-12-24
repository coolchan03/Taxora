import unittest
from decimal import Decimal as D

from taxora.form8814_child_income import election


def run(**kw):
    base = dict(taxable_interest="1000", reviewed=True)
    base.update(kw)
    return election(**base)


class Form8814Tests(unittest.TestCase):
    def test_small_income_only_tax_part(self):
        r = run(taxable_interest="2000")
        self.assertEqual(r["line4"], D("2000.00"))
        self.assertEqual(r["line12"], D("0.00"))
        self.assertEqual(r["line14"], D("650.00"))
        self.assertEqual(r["line15"], D("65.00"))

    def test_at_2700_tax_is_135(self):
        r = run(taxable_interest="2700")
        self.assertEqual(r["line14"], D("1350.00"))
        self.assertEqual(r["line15"], D("135.00"))

    def test_over_base_without_dividends_or_gains(self):
        r = run(taxable_interest="5000")
        self.assertEqual(r["line6"], D("2300.00"))
        self.assertEqual(r["line11"], D("0.00"))
        self.assertEqual(r["line12"], D("2300.00"))
        self.assertEqual(r["line15"], D("135.00"))

    def test_qualified_dividends_and_gain_distributions(self):
        r = run(taxable_interest="1000", ordinary_dividends="3000", qualified_dividends="2000",
                capital_gain_distributions="1000")
        self.assertEqual(r["line4"], D("5000.00"))
        self.assertEqual(r["line6"], D("2300.00"))
        self.assertEqual(r["line7"], D("0.400000"))
        self.assertEqual(r["line8"], D("0.200000"))
        self.assertEqual(r["line9"], D("920.00"))
        self.assertEqual(r["line10"], D("460.00"))
        self.assertEqual(r["line12"], D("920.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(taxable_interest="13500"), dict(more_than_one_form="yes"),
                   dict(ordinary_dividends="100", qualified_dividends="200"), dict(taxable_interest="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()


class MoreThanOneChild(unittest.TestCase):
    def test_line_c_totals(self):
        # Child 1: interest 3,000: line 6 = 300 = line 12; line 14 = 1,650, line 15 = 135.
        # Child 2 (i8814 Fred example): 2,190 qualified dividends and 610 capital gain distributions: line 6 = 100,
        # line 9 = 78.21, line 10 = 21.79, line 12 = 0, line 15 = 135. Totals: 12 = 300, 15 = 270.
        from taxora.form8814_child_income import elections
        r = elections([dict(taxable_interest="3000", reviewed=True),
                       dict(taxable_interest="0", ordinary_dividends="2190", qualified_dividends="2190",
                            capital_gain_distributions="610", reviewed=True)])
        self.assertTrue(r["line_c"])
        t = r["totals"]
        self.assertEqual((t["line9"], t["line10"], t["line12"], t["line15"]),
                         (D("78.21"), D("21.79"), D("300.00"), D("270.00")))
        with self.assertRaises(ValueError):
            elections([dict(taxable_interest="3000", reviewed=True, more_than_one_form=False),
                       dict(taxable_interest="3000", reviewed=True)])
