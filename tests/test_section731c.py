"""Section 731(c) marketable securities (Treas. Reg. 1.731-2(j) Examples 1-3; amounts in cents as dollars)."""
import unittest

from taxora.individual_payroll import WorkpaperError, digest
from taxora.section731c import SCOPE, calculate


def sec(sid, fmv, basis, distributed=False, b732=None, exception=None):
    return {"security_id": sid, "fair_market_value": fmv, "partnership_basis": basis, "distributed": distributed,
            "basis_under_732": b732, "exception": exception}


def run(portfolio, basis="250.00", cash="0.00", share=(1, 2), liquidating=False):
    q = {"partner_id": "A", "outside_basis_before": basis, "money_distributed": cash,
         "other_property_basis_under_732": "0.00", "liquidating": liquidating,
         "net_gain_share": {"numerator": share[0], "denominator": share[1]}, "portfolio": portfolio,
         "scope": dict.fromkeys(SCOPE, True), "source_id": "dist-1", "reviewed": True}
    return calculate(q, digest(q))


class Section731cTests(unittest.TestCase):
    def test_example_1_gain_and_basis(self):
        # A's basis 250; Security X (value and basis 500) is 500 of money with no reduction: 250 of gain.
        # Its 732 basis is 250 (A's outside basis); adding the 250 of 731(c) gain gives 500.
        r = run([sec("X", "500.00", "500.00", True, "250.00")])
        self.assertEqual((r["amount_treated_as_money"], r["gain_731a"], r["gain_from_731c"]),
                         ("500.00", "250.00", "250.00"))
        self.assertEqual(r["securities"][0]["basis"], "500.00")
        self.assertEqual(r["outside_basis_after_733"], "0.00")

    def test_example_2_reduction(self):
        # Net gain before 40 (A 20), after 10 (A 5): reduction 15, so X counts as 85 of money.
        p = [sec("X", "100.00", "70.00", True, "70.00"), sec("Y", "100.00", "80.00"), sec("Z", "100.00", "110.00")]
        r = run(p, basis="1000.00")
        self.assertEqual((r["reduction"], r["amount_treated_as_money"], r["gain_731a"]), ("15.00", "85.00", "0.00"))

    def test_example_3_carried_interest_share(self):
        p = [sec("X", "100.00", "80.00", True, "80.00"), sec("Y", "100.00", "90.00")]
        r = run(p, basis="1000.00", share=(60, 100))
        self.assertEqual((r["reduction"], r["amount_treated_as_money"]), ("12.00", "88.00"))

    def test_exception_and_refusals(self):
        r = run([sec("X", "500.00", "500.00", True, "250.00", "contributed_by_this_partner_d1i")])
        self.assertEqual((r["amount_treated_as_money"], r["gain_731a"]), ("0.00", "0.00"))
        with self.assertRaises(WorkpaperError):
            run([sec("X", "500.00", "500.00", True, "250.00", "some_other_reason")])
        with self.assertRaises(WorkpaperError):
            run([sec("Y", "100.00", "80.00")])  # nothing distributed
        with self.assertRaises(WorkpaperError):
            run([sec("X", "500.00", "500.00", True, "500.00")])  # 250 of gain but no appreciation over 732 basis


if __name__ == "__main__":
    unittest.main()
