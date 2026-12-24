import unittest
from datetime import date
from decimal import Decimal as D

from taxora.state_ga_net_worth_tax import net_worth_tax, normalized_period_end, tax_per_scale


def run(**kw):
    base = dict(net_worth="900000", corporation_type="domestic", reviewed=True)
    base.update(kw)
    return net_worth_tax(**base)


class GaNetWorthTaxTests(unittest.TestCase):
    def test_table_edges(self):
        cases = (("100000", "0.00"), ("100000.01", "125.00"), ("150000", "125.00"), ("150000.01", "150.00"),
                 ("1000000", "500.00"), ("1000000.01", "750.00"), ("22000000", "4500.00"), ("22000000.01", "5000.00"),
                 ("50000000", "5000.00"), ("0", "0.00"), ("-5000", "0.00"))
        for nw, tax in cases:
            self.assertEqual(tax_per_scale(nw), D(tax), nw)

    def test_booklet_short_period_example(self):
        r = run(short_period=True, months=3)
        self.assertEqual(r["tax_per_scale"], D("500.00"))
        self.assertEqual(r["net_worth_tax"], D("125.00"))

    def test_normalized_period_end(self):
        self.assertEqual(normalized_period_end(date(2018, 3, 31)), date(2018, 3, 31))
        self.assertEqual(normalized_period_end(date(2025, 4, 15)), date(2025, 3, 31))
        self.assertEqual(normalized_period_end(date(2025, 4, 16)), date(2025, 4, 30))
        self.assertEqual(normalized_period_end(date(2025, 1, 1)), date(2024, 12, 31))

    def test_full_year_and_initial_return(self):
        self.assertEqual(run()["net_worth_tax"], D("500.00"))
        self.assertEqual(run(initial_return=True, months=5)["net_worth_tax"], D("250.00"))
        self.assertEqual(run(initial_return=True, months=6)["net_worth_tax"], D("500.00"))

    def test_foreign_uses_georgia_net_worth(self):
        r = run(corporation_type="foreign", net_worth="5000000", georgia_net_worth="400000")
        self.assertEqual(r["net_worth_tax"], D("250.00"))

    def test_deficit_owes_nothing(self):
        r = run(net_worth="-20000")
        self.assertEqual(r["net_worth_tax"], D("0.00"))
        self.assertTrue(r["deficit_net_worth"])

    def test_refusals(self):
        cases = (dict(corporation_type="foreign"), dict(corporation_type="foreign", georgia_net_worth="999999999"),
                 dict(georgia_net_worth="1"), dict(months=13), dict(months=0), dict(initial_return=True, short_period=True),
                 dict(corporation_type="llc"), dict(net_worth="abc"), dict(reviewed=False))
        for kw in cases:
            with self.assertRaises(ValueError, msg=str(kw)):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
