import unittest
from decimal import Decimal as D

from taxora.state_tn_fae170 import compute_fae170, delinquent_penalty, franchise_tax


def run(**kw):
    base = dict(net_worth="1000000", net_earnings_schedule_j_line39="300000", credits="1000", payments="20000", reviewed=True)
    base.update(kw)
    return compute_fae170(**base)


class TnFae170Tests(unittest.TestCase):
    def test_total_tax_and_balance(self):
        r = run()
        self.assertEqual(r["a_line3"], D("2500.00"))     # 10,000 hundreds x $0.25
        self.assertEqual(r["b_line5"], D("19500.00"))    # 300,000 x 6.5%
        self.assertEqual(r["line8"], D("22000.00"))
        self.assertEqual(r["line10"], D("21000.00"))
        self.assertEqual(r["line16"], D("1000.00"))
        self.assertEqual(r["balance_due"], D("1000.00"))

    def test_major_fraction_and_minimum(self):
        self.assertEqual(franchise_tax("1000049.99"), D("2500.00"))
        self.assertEqual(franchise_tax("1000050"), D("2500.00"))    # exactly $50 is not more than half
        self.assertEqual(franchise_tax("1000050.01"), D("2500.25"))
        self.assertEqual(franchise_tax("20000"), D("100.00"))        # 50.00 raised to the $100 minimum
        self.assertEqual(franchise_tax("0"), D("100.00"))

    def test_apportionment_and_property_measure(self):
        r = run(apportionment_ratio="0.4", net_earnings_schedule_j_line39="0", credits="0", payments="0")
        self.assertEqual(r["f1_line5"], D("400000.00"))
        self.assertEqual(r["a_line3"], D("1000.00"))
        p = run(property_measure="2000000", net_earnings_schedule_j_line39="0", credits="0", payments="0")
        self.assertEqual(p["a_line3"], D("5000.00"))                  # greater of 1,000,000 or 2,000,000

    def test_loss_has_no_excise_and_overpayment(self):
        r = run(net_earnings_schedule_j_line39="-50000", credits="0", payments="5000")
        self.assertEqual(r["b_line5"], D("0.00"))
        self.assertEqual(r["overpayment"], D("2500.00"))

    def test_manufacturer_cap(self):
        r = run(net_worth="9000000000", manufacturer=True, net_earnings_schedule_j_line39="0", credits="0", payments="0")
        self.assertEqual(r["f1_line5"], D("2000000000"))
        self.assertEqual(r["a_line3"], D("5000000.00"))

    def test_delinquent_penalty(self):
        self.assertEqual(delinquent_penalty("21000", 45), D("2100.00"))   # two 30-day periods x 5%
        self.assertEqual(delinquent_penalty("21000", 400), D("5250.00"))  # capped at 25%
        self.assertEqual(delinquent_penalty("100", 10), D("15.00"))       # $15 minimum
        self.assertEqual(delinquent_penalty("500", 0), D("0.00"))

    def test_refusals(self):
        cases = (dict(short_period=True), dict(consolidated_net_worth=True), dict(credits="999999"),
                 dict(apportionment_ratio="1.5"), dict(payments="-1"), dict(reviewed=False))
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
