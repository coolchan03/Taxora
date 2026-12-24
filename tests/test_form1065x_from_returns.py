"""Form 1065-X Part II from two Form 1065 returns' Schedule K values (synthetic; 2025 i1065x Part II)."""
import unittest
from decimal import Decimal as D

from taxora.diagnostics import DiagnosticError
from taxora.form1065_return import build
from taxora.form1065x import from_schedules_k

from test_form1065_return import return_input


class FromReturns(unittest.TestCase):
    def setUp(self):
        self.k = build(return_input())["forms"]["schedule_k"]["values"]

    def test_changed_lines_only(self):
        c = dict(self.k, **{"1": self.k["1"] + 500, "4c": D("250.00")})
        r = from_schedules_k(self.k, c, reviewed=True, explanations={"1": "Missed income", "4": "Guaranteed payment"})
        self.assertEqual(set(r["lines"]), {"1", "4"})
        self.assertEqual(r["lines"]["1"], {"a": D("80000.00"), "b": D("500.00"), "c": D("80500.00")})
        self.assertEqual(r["lines"]["4"]["c"], D("250.00"))   # Part II line 4 is Schedule K line 4c

    def test_refusals(self):
        with self.assertRaises(DiagnosticError):
            from_schedules_k(self.k, dict(self.k), reviewed=True)
        with self.assertRaises(DiagnosticError):      # a change needs a Part V explanation
            from_schedules_k(self.k, dict(self.k, **{"5": D("1.00")}), reviewed=True)


if __name__ == "__main__":
    unittest.main()
