import unittest
from decimal import Decimal as D

from taxora.state_ms_pte_credit import compute_84_161


def ent(n, inc, tax):
    return {"name": f"Entity {n}", "fein": f"00-000000{n}", "taxable_income": inc, "tax_paid": tax}


class Ms84161Tests(unittest.TestCase):
    def test_credit_limited_to_tax_due(self):
        r = compute_84_161([ent(1, "10000", "400"), ent(2, "20000", "800")], additional_entities=[ent(3, "5000", "200")],
                           net_income_tax_due="1000", reviewed=True)
        self.assertEqual((r["line1C"], r["line1D"]), (D("30000.00"), D("1200.00")))
        self.assertEqual((r["line2C"], r["line2D"]), (D("5000.00"), D("200.00")))
        self.assertEqual((r["line3C"], r["line3D"]), (D("35000.00"), D("1400.00")))
        self.assertEqual((r["line5"], r["line6"]), (D("1000.00"), D("400.00")))

    def test_credit_below_tax_due(self):
        r = compute_84_161([ent(1, "10000", "400")], net_income_tax_due="900", reviewed=True)
        self.assertEqual((r["line5"], r["line6"]), (D("400.00"), D("0.00")))

    def test_refusals(self):
        bad = (dict(entities=[ent(i, "1", "1") for i in range(11)]), dict(entities=[{"name": "", "fein": "1"}]),
               dict(entities=[ent(1, "-1", "0")]), dict(entities=[], net_income_tax_due="-1"), dict(entities=[], reviewed=False))
        for kw in bad:
            args = {"entities": [], "net_income_tax_due": "0", "reviewed": True, **kw}
            with self.assertRaises(ValueError, msg=str(kw)):
                compute_84_161(**args)


if __name__ == "__main__":
    unittest.main()
