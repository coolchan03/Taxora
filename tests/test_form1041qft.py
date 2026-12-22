"""Hand-checked synthetic tests for Form 1041-QFT (2025)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form1041qft import qft_return

D = Decimal


class QFTTests(unittest.TestCase):
    def test_single_trust(self):
        # income 4,000 + 1,000 = 5,000; deductions 500; taxable 4,500;
        # tax 315 + 24% x 1,350 = 639.00
        out = qft_return(trusts=[{"1a": "4000", "4": "1000", "7": "500"}], payments="700",
                         reviewed=True, credited_to_next_year="11")
        self.assertEqual(out["lines"]["11"], D("4500.00"))
        self.assertEqual(out["lines"]["12"], D("639.00"))
        self.assertEqual(out["lines"]["20"], D("61.00"))
        self.assertEqual(out["lines"]["21b"], D("50.00"))
        self.assertFalse(out["composite"])

    def test_composite_taxes_each_trust_separately(self):
        # 3,000 at 10% twice = 600, not the schedule tax on 6,000; a loss trust does not offset.
        out = qft_return(trusts=[{"1a": "3000"}, {"1a": "3000"}, {"6": "100"}], niit="5",
                         reviewed=True)
        self.assertEqual(out["lines"]["11"], D("5900.00"))
        self.assertEqual(out["lines"]["12"], D("600.00"))
        self.assertEqual(out["lines"]["16"], D("605.00"))
        self.assertEqual(out["lines"]["19"], D("605.00"))

    def test_schedule_d_tax_required_and_used(self):
        trust = {"2a": "1000", "2b": "1000"}
        with self.assertRaises(DiagnosticError):
            qft_return(trusts=[trust], reviewed=True)
        out = qft_return(trusts=[dict(trust, schedule_d_tax="0")], reviewed=True)
        self.assertEqual(out["lines"]["12"], D("0.00"))

    def test_refusals(self):
        for kw in ({"trusts": []}, {"trusts": [{"1a": "-1"}]}, {"trusts": [{"2b": "1"}]},
                   {"trusts": [{"zz": "1"}]}, {"trusts": [{"1a": "100"}], "credits": "11"},
                   {"trusts": [{"1a": "100", "schedule_d_tax": "1"}]},
                   {"trusts": [{}], "reviewed": False}):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                qft_return(**{"reviewed": True, **kw})


if __name__ == "__main__":
    unittest.main()
