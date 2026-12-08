"""Schedule M-1 reconciliation, printed Form 1120 lines 1-10. Synthetic amounts only.

Printed lines (verified in printed Form 1120 text):
  1 net income per books; 2 federal income tax per books; 3 excess capital losses;
  4 income subject to tax not recorded on books; 5 expenses on books not deducted;
  6 = 1..5; 7 income on books not on return; 8 deductions not charged to books;
  9 = 7..8; 10 = 6 - 9 (must equal page 1 line 28 taxable income before NOL and special deductions).
"""
import unittest
from decimal import Decimal

from taxora.schedule_m1 import reconcile, tie_to_page1_line28
from taxora.diagnostics import DiagnosticError


class ScheduleM1Tests(unittest.TestCase):
    def test_line_flow_exact_cents(self):
        r = reconcile(
            net_income_per_books="100000.00",
            federal_income_tax_per_books="21000.00",
            excess_capital_losses="0.00",
            income_not_recorded_on_books="500.25",
            expenses_not_deducted="2000.00",
            income_on_books_not_on_return="1000.00",
            deductions_not_charged_to_books="3000.25",
        )
        self.assertEqual(r["6"], Decimal("123500.25"))
        self.assertEqual(r["9"], Decimal("4000.25"))
        self.assertEqual(r["10"], Decimal("119500.00"))

    def test_missing_input_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            reconcile(None, "0", "0", "0", "0", "0", "0")
        self.assertEqual(ctx.exception.diagnostic.form, "Schedule M-1")

    def test_tie_matches_page1_line28(self):
        self.assertEqual(tie_to_page1_line28(Decimal("119500.00"), "119500.00"), [])

    def test_tie_mismatch_names_lines(self):
        diags = tie_to_page1_line28(Decimal("119500.00"), "119000.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].form, "Schedule M-1")
        self.assertEqual(diags[0].line, "10 / 28")


if __name__ == "__main__":
    unittest.main()
