import unittest
from decimal import Decimal as D

from taxora.state_tn_fae170 import compute_fae170, delinquent_penalty, franchise_tax, franchise_units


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

    @unittest.skipUnless(__import__("os").environ.get("TAXORA_STATES")=="1","state workpaper gated off in v1.0")
    def test_any_partial_hundred_counts_as_full_unit(self):
        # Owner decision: base rounded UP to the next $100 before the $0.25 rate.
        self.assertEqual(franchise_units("1"), 1)                    # $1 -> one $100 unit
        self.assertEqual(franchise_units("100"), 1)                  # exactly $100 -> one unit
        self.assertEqual(franchise_units("100.01"), 2)               # $100.01 -> two units
        self.assertEqual(franchise_units("1000000"), 10000)
        self.assertEqual(franchise_units("1000049.99"), 10001)       # remainder of $49.99 still counts
        self.assertEqual(franchise_units("0"), 0)

    @unittest.skipUnless(__import__("os").environ.get("TAXORA_STATES")=="1","state workpaper gated off in v1.0")
    def test_franchise_tax_per_unit(self):
        self.assertEqual(franchise_tax("1000000"), D("2500.00"))     # 10,000 x $0.25
        self.assertEqual(franchise_tax("1000000.01"), D("2500.25"))  # 10,001 x $0.25
        self.assertEqual(franchise_tax("1000050"), D("2500.25"))     # $50 remainder counts as a full $100
        self.assertEqual(franchise_tax("1000100.01"), D("2500.50"))  # 10,002 x $0.25

    @unittest.skipUnless(__import__("os").environ.get("TAXORA_STATES")=="1","state workpaper gated off in v1.0")
    def test_minimum_applies(self):
        self.assertEqual(franchise_tax("1"), D("100.00"))            # one unit = $0.25, raised to $100
        self.assertEqual(franchise_tax("100"), D("100.00"))
        self.assertEqual(franchise_tax("100.01"), D("100.00"))       # two units = $0.50, raised to $100
        self.assertEqual(franchise_tax("20000"), D("100.00"))        # 200 units = $50, raised to $100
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
