"""Partnership minimum gain (synthetic, 1.704-2(m) Example 1)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.minimum_gain import calculate, tier1_by_liability


def q(amount, basis, prior=None, **kw):
    x = {"tax_year": 2025, "partners": ["LP", "GP"], "prior_minimum_gain_shares": prior or {},
         "liabilities": [{"liability_id": "NOTE", "property_id": "BLDG", "amount_end": amount, "basis_end": basis,
                          "basis_kind": "adjusted_tax_basis"}],
         "nonrecourse_deduction_ratios": {"LP": "90", "GP": "10"}, "proceeds_distributions": {},
         "chargeback_exceptions": {}, "consistency_test_reviewed": True, "source_id": "src-mg", "reviewed": True}
    x.update(kw)
    return x


def run(x):
    return calculate(x, digest(x))


class MinimumGain(unittest.TestCase):
    def test_example_1_year_3(self):
        m = run(q("800000.00", "730000.00"))
        self.assertEqual(m["partnership_minimum_gain"], "70000.00")
        self.assertEqual(m["nonrecourse_deductions"], "70000.00")
        self.assertEqual(m["partners"]["LP"]["minimum_gain_share"], "63000.00")
        self.assertEqual(m["partners"]["GP"]["minimum_gain_share"], "7000.00")
        self.assertEqual(tier1_by_liability(m), {"NOTE": {"LP": "63000.00", "GP": "7000.00"}})

    def test_example_1_iv_repayment_by_contributions(self):
        prior = {"LP": "63000.00", "GP": "7000.00"}
        m = run(q("640000.00", "640000.00", prior, chargeback_exceptions={"LP": "63000.00", "GP": "7000.00"}))
        self.assertEqual(m["net_change"], "-70000.00")
        self.assertEqual(m["partners"]["LP"]["share_of_net_decrease"], "63000.00")
        self.assertEqual(m["partners"]["LP"]["minimum_gain_chargeback"], "0.00")
        self.assertEqual(m["partners"]["GP"]["minimum_gain_share"], "0.00")
        m = run(q("640000.00", "640000.00", prior))  # without the exception, the chargeback applies
        self.assertEqual(m["partners"]["GP"]["minimum_gain_chargeback"], "7000.00")

    def test_proceeds_and_refusals(self):
        m = run(q("800000.00", "730000.00", proceeds_distributions={"LP": "20000.00"}))
        self.assertEqual(m["nonrecourse_deductions"], "50000.00")
        self.assertEqual(m["partners"]["LP"]["minimum_gain_share"], "65000.00")  # 45,000 + 20,000
        bad = q("800000.00", "730000.00")
        bad["liabilities"].append({"liability_id": "N2", "property_id": "BLDG", "amount_end": "1.00",
                                   "basis_end": "0", "basis_kind": "book_value"})
        for x in (bad, q("800000.00", "730000.00", proceeds_distributions={"LP": "80000.00"}),
                  q("800000.00", "730000.00", consistency_test_reviewed=False),
                  q("640000.00", "640000.00", {"LP": "63000.00", "GP": "7000.00"},
                    chargeback_exceptions={"LP": "64000.00"}),  # exception above the partner's share
                  q("800000.00", "730000.00", chargeback_exceptions={"LP": "1.00"})):
            with self.assertRaises(WorkpaperError):
                run(x)


if __name__ == "__main__":
    unittest.main()
