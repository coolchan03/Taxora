"""Hand-checked synthetic tests for Schedule L (Form 990)."""
import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form990_schedule_l import schedule_l

D = Decimal
LOANS = [{"name": "Synthetic A", "original": "5000", "balance": "1200", "owed_to_organization": True},
         {"name": "Synthetic B", "original": "900", "balance": "300", "owed_to_organization": False}]
PART_X = {"5": "1000", "6": "200", "22": "300"}


class ScheduleLTests(unittest.TestCase):
    def test_totals_and_tie(self):
        out = schedule_l(reviewed=True, loans=LOANS, part_x_lines=PART_X,
                         section_4958_tax="250", tax_reimbursed="100")
        self.assertEqual(out["II_total_balance"], D("1500.00"))
        self.assertEqual(out["II_total_original"], D("5900.00"))
        self.assertEqual(out["I_3"], D("100.00"))
        ez = schedule_l(reviewed=True, loans=LOANS, form_990ez=True)
        self.assertEqual(ez["II_owed_to_organization"], D("1200.00"))

    def test_refusals(self):
        for kw in ({"loans": LOANS}, {"loans": LOANS, "part_x_lines": dict(PART_X, **{"6": "0"})},
                   {"loans": LOANS, "part_x_lines": dict(PART_X, **{"22": "0"})},
                   {"tax_reimbursed": "1", "form_990ez": True},
                   {"loans": [dict(LOANS[0], balance="-1")], "form_990ez": True},
                   {"form_990ez": True, "reviewed": False}):
            with self.subTest(kw=kw), self.assertRaises(DiagnosticError):
                schedule_l(**{"reviewed": True, **kw})


if __name__ == "__main__":
    unittest.main()
