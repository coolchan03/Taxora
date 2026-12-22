"""Hand-checked synthetic tests for Form 1041-T (2025)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form1041t import allocation

D = Decimal


def ben(n, amount, individual=True):
    return {"name": f"Synthetic {n}", "tin": f"00-{n:07d}", "individual": individual, "amount": amount}


class T1041TTests(unittest.TestCase):
    def test_percentages_and_order(self):
        out = allocation(allocated_total="3000", estimated_payments_made="4000", reviewed=True,
                         beneficiaries=[ben(1, "1000", False), ben(2, "2000")])
        self.assertEqual([r["tin"] for r in out["2"]], ["00-0000002", "00-0000001"])
        self.assertEqual([r["e"] for r in out["2"]], [D("66.67"), D("33.33")])
        self.assertEqual(out["4"], D("3000.00"))
        self.assertEqual(out["3"], D("0.00"))

    def test_additional_sheet(self):
        out = allocation(allocated_total="1200", estimated_payments_made="1200", reviewed=True,
                         beneficiaries=[ben(i, "100") for i in range(1, 13)])
        self.assertEqual(len(out["2"]), 10)
        self.assertEqual(out["3"], D("200.00"))

    def test_refusals(self):
        good = {"allocated_total": "100", "estimated_payments_made": "100",
                "beneficiaries": [ben(1, "100")], "reviewed": True}
        for change in ({"reviewed": False}, {"estimated_payments_made": "99"}, {"beneficiaries": []},
                       {"beneficiaries": [ben(1, "99")]}, {"beneficiaries": [ben(1, "0")]},
                       {"beneficiaries": [dict(ben(1, "100"), tin="")]}):
            with self.subTest(change=change), self.assertRaises(DiagnosticError):
                allocation(**{**good, **change})


if __name__ == "__main__":
    unittest.main()
