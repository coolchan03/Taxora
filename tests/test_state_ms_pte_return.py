import unittest
from decimal import Decimal as D

from taxora.state_ms_pte_return import compute_84_105


def run(**kw):
    base = dict(entity="s_corporation", taxable_capital="1250000", net_taxable_income="40000", income_tax_credits="100",
                prior_overpayment="100", estimated_payments="2000", underestimate_charge="10", late_interest="5", reviewed=True)
    base.update(kw)
    return compute_84_105(**base)


class MsPteReturnTests(unittest.TestCase):
    def test_s_corp_franchise_and_composite_balance_due(self):
        r = run()
        self.assertEqual(r["line2"], D("863"))   # (1,250,000-100,000)/1000 = 1,150 x 0.75 = 862.50 -> 863
        self.assertEqual(r["line4"], D("863"))
        self.assertEqual(r["line6"], D("1700"))  # 200 + 30,000 x 5%
        self.assertEqual(r["line8"], D("1600"))
        self.assertEqual(r["line9"], D("2463"))
        self.assertEqual(r["line13"], D("2100"))
        self.assertEqual(r["line14"], D("363"))
        self.assertEqual(r["line19"], D("378"))  # 363 + 10 + 5

    def test_overpayment_split(self):
        r = run(net_taxable_income="0", income_tax_credits="0", estimated_payments="1000", prior_overpayment="0",
                underestimate_charge="0", late_interest="0", overpayment_credited="100")
        self.assertEqual(r["line9"], D("863"))
        self.assertEqual(r["line20"], D("137"))
        self.assertEqual(r["line22"], D("37"))
        self.assertEqual(r["line19"], D("0"))

    def test_minimum_franchise_tax_and_partnership(self):
        self.assertEqual(run(taxable_capital="50000", net_taxable_income="0", income_tax_credits="0", late_interest="0")["line2"], D("25"))
        p = compute_84_105(entity="partnership", net_taxable_income="8000", reviewed=True)
        self.assertEqual(p["line6"], D("120"))   # 4% of 3,000 on the second band
        self.assertEqual(p["line9"], D("120"))
        self.assertNotIn("line2", p)

    def test_credit_cannot_make_tax_negative(self):
        self.assertEqual(run(franchise_credit="5000", late_interest="0")["line4"], D("0"))
        self.assertEqual(run(income_tax_credits="9999", late_interest="0")["line8"], D("0"))

    def test_refusals(self):
        for kw in (dict(fee_in_lieu=True), dict(fiscal_year_rate_change=True), dict(entity="llc"), dict(taxable_capital="-1"),
                   dict(reviewed=False), dict(overpayment_credited="5"),
                   dict(estimated_payments="9000", late_interest="5")):
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)
        with self.assertRaises(ValueError):
            compute_84_105(entity="partnership", taxable_capital="100", reviewed=True)


if __name__ == "__main__":
    unittest.main()
