import unittest
from decimal import Decimal as D

from taxora.form8615_kiddie_tax import kiddie_tax


def run(**kw):
    base = dict(unearned_income="6000", child_taxable_income="3300", parent_taxable_income="160000",
                parent_tax_line10="25028", parent_status="mfj", child_status="single", reviewed=True)
    base.update(kw)
    return kiddie_tax(**base)


class Form8615Tests(unittest.TestCase):
    def test_parent_rate_applies_to_net_unearned_income(self):
        # 22% worksheet: tax(163,300) = 0.22 x 163,300 - 10,172 = 25,754; minus parent's 25,028 = 726.
        r = run()
        self.assertEqual(r["line3"], D("3300.00"))
        self.assertEqual(r["line5"], D("3300.00"))
        self.assertEqual(r["line9"], D("25754.00"))
        self.assertEqual(r["line11"], D("726.00"))
        self.assertEqual(r["line15"], D("0.00"))
        self.assertEqual(r["line17"], D("333.00"))
        self.assertEqual(r["line18"], D("726.00"))

    def test_other_children_share_proportionally(self):
        r = run(other_children_line5="1700")
        self.assertEqual(r["line9"], D("26128.00"))
        self.assertEqual(r["line12b"], D("0.660000"))
        self.assertEqual(r["line13"], D("726.00"))

    def test_child_income_above_net_unearned(self):
        r = run(child_taxable_income="5000")
        self.assertEqual(r["line14"], D("1700.00"))
        self.assertEqual(r["line15"], D("171.00"))
        self.assertEqual(r["line16"], D("897.00"))
        self.assertEqual(r["line17"], D("503.00"))
        self.assertEqual(r["line18"], D("897.00"))

    def test_stops(self):
        self.assertEqual(run(unearned_income="2700")["stopped"], "line 3 is zero or less")
        self.assertEqual(run(child_taxable_income="0")["stopped"], "line 5 is zero")

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(child_itemized=True), dict(worksheet_route=True), dict(form_2555=True),
                   dict(parent_status="x"), dict(unearned_income="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
