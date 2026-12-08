"""Balance-sheet and trial-balance checks. Synthetic amounts only."""
import unittest
from decimal import Decimal

from taxora.balance_check import check_balance_sheet, check_trial_balance
from taxora.diagnostics import DiagnosticError


class BalanceSheetTests(unittest.TestCase):
    def test_balanced_sheet_passes(self):
        r = check_balance_sheet({"cash": "1000.00", "ar": "200.00"}, {"ap": "150.00"}, {"capital": "1050.00"})
        self.assertTrue(r.balanced)
        self.assertEqual(r.difference, Decimal("0.00"))
        self.assertEqual(r.messages, ())

    def test_difference_is_reported_exactly(self):
        r = check_balance_sheet({"cash": "1200.00"}, {"ap": "1150.00"}, {})
        self.assertFalse(r.balanced)
        self.assertEqual(r.difference, Decimal("50.00"))
        self.assertIn("difference 50.00", r.messages[0])
        self.assertIn("assets 1200.00", r.messages[0])

    def test_negative_difference_reports_sign(self):
        r = check_balance_sheet({"cash": "10.00"}, {}, {"capital": "10.01"})
        self.assertEqual(r.difference, Decimal("-0.01"))
        self.assertFalse(r.balanced)

    def test_cents_are_exact(self):
        r = check_balance_sheet({"a": "0.10", "b": "0.20"}, {}, {"e": "0.30"})
        self.assertTrue(r.balanced)

    def test_missing_amount_is_refused_not_zeroed(self):
        with self.assertRaises(DiagnosticError):
            check_balance_sheet({"cash": None}, {}, {})

    def test_non_mapping_is_refused(self):
        with self.assertRaises(DiagnosticError):
            check_balance_sheet(["cash"], {}, {})


class DiagnosticsMigrationTests(unittest.TestCase):
    def test_balance_sheet_mismatch_yields_diagnostic_with_line_and_fix(self):
        r = check_balance_sheet({"cash": "1200.00"}, {"ap": "1150.00"}, {})
        self.assertEqual(len(r.diagnostics), 1)
        d = r.diagnostics[0]
        self.assertEqual(d.form, "Balance sheet")
        self.assertTrue(d.line)
        self.assertTrue(d.fix)
        self.assertIn("50.00", d.message)

    def test_balanced_sheet_has_no_diagnostics(self):
        r = check_balance_sheet({"cash": "1.00"}, {}, {"e": "1.00"})
        self.assertEqual(r.diagnostics, ())

    def test_trial_balance_mismatch_yields_diagnostic(self):
        r = check_trial_balance({"cash": "500.00"}, {"revenue": "450.00"})
        self.assertEqual(len(r.diagnostics), 1)
        self.assertEqual(r.diagnostics[0].form, "Trial balance")


class TrialBalanceTests(unittest.TestCase):
    def test_balanced_trial_balance_passes(self):
        r = check_trial_balance({"cash": "500.00", "expense": "100.00"}, {"revenue": "600.00"})
        self.assertTrue(r.balanced)

    def test_unbalanced_trial_balance_reports_difference(self):
        r = check_trial_balance({"cash": "500.00"}, {"revenue": "450.00"})
        self.assertFalse(r.balanced)
        self.assertEqual(r.difference, Decimal("50.00"))
        self.assertIn("debits 500.00 vs credits 450.00", r.messages[0])


if __name__ == "__main__":
    unittest.main()
