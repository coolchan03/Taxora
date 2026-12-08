"""Schedule M-2 roll-forward, printed Form 1120 (2025). Synthetic amounts only."""
import unittest
from decimal import Decimal

from taxora.schedule_m2 import roll_forward, tie_to_schedule_l_line25
from taxora.diagnostics import DiagnosticError


class ScheduleM2Tests(unittest.TestCase):
    def test_roll_forward_exact_cents(self):
        r = roll_forward("1000.00", "250.25", "10.00", "50.00", "0.00", "5.25", "20.00")
        self.assertEqual(r["4"], Decimal("1260.25"))
        self.assertEqual(r["7"], Decimal("75.25"))
        self.assertEqual(r["8"], Decimal("1185.00"))

    def test_deficit_ending_balance_is_reported_not_refused(self):
        r = roll_forward("0.00", "-500.00", "0.00", "0.00", "0.00", "0.00", "0.00")
        self.assertEqual(r["8"], Decimal("-500.00"))

    def test_negative_distribution_refused(self):
        with self.assertRaises(DiagnosticError):
            roll_forward("0", "0", "0", "-1.00", "0", "0", "0")

    def test_negative_decrease_refused(self):
        with self.assertRaises(DiagnosticError):
            roll_forward("0", "0", "0", "0", "0", "0", "-1.00")

    def test_blank_input_refused_not_zeroed(self):
        with self.assertRaises(DiagnosticError):
            roll_forward(None, "0", "0", "0", "0", "0", "0")

    def test_tie_matches_schedule_l_line25(self):
        self.assertEqual(tie_to_schedule_l_line25(Decimal("1185.00"), "1185.00"), [])

    def test_tie_mismatch_names_line_8_and_25(self):
        diags = tie_to_schedule_l_line25(Decimal("1185.00"), "1100.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].form, "Schedule M-2")
        self.assertEqual(diags[0].line, "8 / 25")


if __name__ == "__main__":
    unittest.main()
