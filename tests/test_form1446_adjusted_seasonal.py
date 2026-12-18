"""1446 adjusted seasonal amount (taxora/form1446_adjusted_seasonal.py), hand-checked from 6655(e)(3)(C)."""
import unittest
from decimal import Decimal as D

from taxora.form1446_adjusted_seasonal import adjusted_seasonal_amount


def run(**kw):
    a = dict(corporate_partner=False, ecti_before_filing_month={"ordinary": "300000"}, base_pct_before="0.30",
             base_pct_through="0.50", max_six_month_base_pct="0.75", prior_installments_paid="0", reviewed=True)
    a.update(kw)
    return adjusted_seasonal_amount(**a)


class SeasonalTests(unittest.TestCase):
    def test_statute_steps(self):
        # 300,000 / 0.30 = 1,000,000 annualized; tax at 37% = 370,000; x 0.50 = 185,000.
        r = run()
        self.assertEqual(r["amount"], D("185000.00"))
        self.assertEqual(r["installment"], D("185000.00"))

    def test_prior_installments_and_floor(self):
        self.assertEqual(run(prior_installments_paid="100000")["installment"], D("85000.00"))
        self.assertEqual(run(prior_installments_paid="200000")["installment"], D("0.00"))

    def test_kinds_and_corporate(self):
        # 150,000 ordinary (37%) + 150,000 adjusted net capital gain (20%): (55,500 + 30,000) / 0.30 = 285,000 x 0.50.
        r = run(ecti_before_filing_month={"ordinary": "150000", "adjusted_net_capital_gain": "150000"})
        self.assertEqual(r["amount"], D("142500.00"))
        # Corporate partner: 21% on 300,000 / 0.30 = 210,000 x 0.50 = 105,000.
        self.assertEqual(run(corporate_partner=True)["amount"], D("105000.00"))

    def test_refusals(self):
        for kw in (dict(max_six_month_base_pct="0.69"), dict(base_pct_before="0"), dict(base_pct_through="0.20"),
                   dict(base_pct_before=0.3), dict(prior_installments_paid="-1"),
                   dict(ecti_before_filing_month={"bogus": "1"}), dict(ecti_before_filing_month={"ordinary": "-1"}),
                   dict(corporate_partner=None), dict(reviewed=False)):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
