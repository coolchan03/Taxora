import unittest
from decimal import Decimal as D

from taxora.form1116_foreign_tax_credit import category_credit, summary


def cat(**kw):
    base = dict(category="general", taxes_paid_line9="3000", foreign_income_line15="20000", taxable_income_line18="100000",
                regular_tax_line20="15000", reviewed=True)
    base.update(kw)
    return category_credit(**base)


class Form1116Tests(unittest.TestCase):
    def test_limitation_by_ratio(self):
        r = cat()
        self.assertEqual(r["line19"], D("0.2"))
        self.assertEqual(r["line21"], D("3000.00"))
        self.assertEqual(r["line24"], D("3000.00"))

    def test_limited_by_ratio_below_taxes_paid(self):
        r = cat(taxes_paid_line9="5000", foreign_income_line15="12345.67")
        self.assertEqual(r["line19"], D("0.1235"))        # 0.1234567 -> 0.1235
        self.assertEqual(r["line21"], D("1852.50"))
        self.assertEqual(r["line24"], D("1852.50"))

    def test_ratio_capped_at_one_and_zero_income(self):
        self.assertEqual(cat(foreign_income_line15="200000")["line19"], D("1"))
        r = cat(foreign_income_line15="-500")
        self.assertEqual(r["line19"], D("0"))
        self.assertEqual(r["line24"], D("0.00"))

    def test_carryover_and_reduction(self):
        r = cat(taxes_paid_line9="1000", carryover_line10="500", reduction_line12="200", reclassified_line13="100")
        self.assertEqual(r["line14"], D("1400.00"))
        self.assertEqual(cat(category="951a", carryover_line10="900")["line14"], D("3000.00"))

    def test_summary_two_categories(self):
        g = cat()
        p = cat(category="passive", taxes_paid_line9="800", foreign_income_line15="4000")   # ratio .04 -> 600
        s = summary([g, p], reviewed=True)
        self.assertEqual(s["line32"], D("3600.00"))
        self.assertEqual(s["line33"], D("3600.00"))
        self.assertEqual(s["line35"], D("3600.00"))
        s = summary([g, p], boycott_reduction_line34="100", reviewed=True)
        self.assertEqual(s["line35"], D("3500.00"))

    def test_summary_capped_by_regular_tax(self):
        s = summary([cat(regular_tax_line20="2000", foreign_income_line15="100000", taxes_paid_line9="9000")], reviewed=True)
        self.assertEqual(s["line33"], D("2000.00"))

    def test_refusals(self):
        for kw in (dict(category="x"), dict(sanctioned_country_taxes=True), dict(qdcg_adjustment_needed=True),
                   dict(category="lump_sum"), dict(taxes_paid_line9="-1"), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                cat(**kw)
        with self.assertRaises(ValueError):
            summary([cat(), cat(regular_tax_line20="1")], reviewed=True)
        with self.assertRaises(ValueError):
            summary([cat(), cat()], reviewed=True)
        with self.assertRaises(ValueError):
            summary([], reviewed=True)


if __name__ == "__main__":
    unittest.main()
