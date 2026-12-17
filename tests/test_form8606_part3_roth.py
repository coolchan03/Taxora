import unittest
from decimal import Decimal as D

from taxora.form8606_part3_roth import roth_distributions


def run(**kw):
    base = dict(line19="20000", homebuyer_expenses="0", prior_homebuyer_distributions="0",
                roth_contribution_basis="12000", conversion_basis="3000", reviewed=True)
    base.update(kw)
    return roth_distributions(**base)


class Form8606Part3Tests(unittest.TestCase):
    def test_taxable_after_contribution_and_conversion_basis(self):
        r = run()
        self.assertEqual(r["line23"], D("8000.00"))
        self.assertEqual(r["line25a"], D("5000.00"))
        self.assertEqual(r["line25c"], D("5000.00"))
        self.assertTrue(r["additional_tax_may_apply"])

    def test_homebuyer_reduces_distribution(self):
        r = run(line19="20000", homebuyer_expenses="9000", roth_contribution_basis="20000")
        self.assertEqual(r["line21"], D("11000.00"))
        self.assertEqual(r["line23"], D("0.00"))
        self.assertEqual(r["line25c"], D("0.00"))

    def test_disaster_and_repayment_reductions(self):
        r = run(qualified_disaster_25b="1000", repayments_treated_as_rollovers="500")
        self.assertEqual(r["line25c"], D("3500.00"))

    def test_refusals(self):
        for kw in (dict(reviewed=False), dict(homebuyer_expenses="9000", prior_homebuyer_distributions="2000"),
                   dict(qualified_disaster_25b="6000"), dict(repayments_treated_as_rollovers="5001"),
                   dict(line19="-1")):
            with self.assertRaises(ValueError):
                run(**kw)


if __name__ == "__main__":
    unittest.main()
