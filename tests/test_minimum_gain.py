"""Partnership minimum gain (synthetic, 1.704-2(m) Example 1)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.minimum_gain import calculate, calculate_partner_nonrecourse, tier1_by_liability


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


def pn(amount, basis, **kw):
    li = {"liability_id": "LOAN", "property_id": "PROP", "amount_end": amount, "basis_end": basis,
          "basis_kind": "adjusted_tax_basis", "economic_risk_of_loss": {"A": amount}, "prior_shares": {},
          "proceeds_distributions": {}, "chargeback_exceptions": {}}
    li.update(kw)
    x = {"tax_year": 2025, "partners": ["A", "B"], "liabilities": [li], "source_id": "src-pn", "reviewed": True}
    return calculate_partner_nonrecourse(x, digest(x))


class PartnerNonrecourse(unittest.TestCase):
    def test_example_2_guarantee_then_repayment(self):
        # 1.704-2(f)(7) Example 2: A guarantees the $100 loan, so A's $50 share becomes partner nonrecourse
        # debt minimum gain; when the loan is repaid, A is charged back $50.
        m = pn("0", "0", economic_risk_of_loss={}, prior_shares={"A": "50.00"})
        self.assertEqual(m["partners"]["A"]["partner_minimum_gain_chargeback"], "50.00")
        self.assertEqual(m["partners"]["B"]["partner_minimum_gain_chargeback"], "0.00")
        self.assertEqual(m["partners"]["A"]["partner_nonrecourse_debt_minimum_gain"], "0.00")

    def test_deductions_follow_economic_risk(self):
        m = pn("1000.00", "700.00", economic_risk_of_loss={"A": "750.00", "B": "250.00"})
        self.assertEqual(m["partners"]["A"]["partner_nonrecourse_deductions"], "225.00")
        self.assertEqual(m["partners"]["B"]["partner_nonrecourse_deductions"], "75.00")
        self.assertTrue(m["review"])
        m = pn("1000.00", "700.00", proceeds_distributions={"A": "100.00"})
        self.assertEqual(m["liabilities"][0]["partner_nonrecourse_deductions"], "200.00")
        self.assertEqual(m["partners"]["A"]["partner_nonrecourse_debt_minimum_gain"], "300.00")

    def test_refusals(self):
        for kw in ({"economic_risk_of_loss": {}}, {"economic_risk_of_loss": {"A": "2000.00"}},
                   {"proceeds_distributions": {"A": "400.00"}}, {"chargeback_exceptions": {"A": "1.00"}},
                   {"basis_kind": "fair_value"}):
            with self.assertRaises(WorkpaperError):
                pn("1000.00", "700.00", **kw)
        m = pn("1000.00", "1000.00", prior_shares={"A": "300.00"}, chargeback_exceptions={"A": "300.00"})
        self.assertEqual(m["partners"]["A"]["partner_minimum_gain_chargeback"], "0.00")


if __name__ == "__main__":
    unittest.main()
