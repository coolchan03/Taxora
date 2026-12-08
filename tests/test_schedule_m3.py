"""Schedule M-3 (Form 1120) Part I line 11 and Part II line 30 ties. Synthetic amounts only.

Printed notes (Schedule M-3 2025, pdftotext of irs.gov/pub/irs-pdf/f1120sm3.pdf):
  Part I line 11 = combine lines 4 through 10.
  Part I line 11 must equal Part II line 30 column (a) (or Schedule M-1 line 1).
  Part II line 30 column (d) must equal Form 1120 page 1 line 28.
"""
import unittest
from decimal import Decimal

from taxora.schedule_m3 import (
    part1_line11,
    tie_part1_line11_to_part2_line30a,
    tie_part2_line30d_to_page1_line28,
)
from taxora.diagnostics import DiagnosticError


class ScheduleM3Tests(unittest.TestCase):
    def test_part1_line11_combines_lines_4_through_10(self):
        total = part1_line11(
            {"4": "1000.00", "5": "-100.00", "6": "-50.00", "7a": "0.00",
             "7b": "25.00", "7c": "10.00", "8": "0.00", "9": "0.00", "10a": "0.00"}
        )
        self.assertEqual(total, Decimal("885.00"))

    def test_missing_line_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            part1_line11({"4": None})
        self.assertEqual(ctx.exception.diagnostic.form, "Schedule M-3")

    def test_part1_line11_ties_to_part2_line30a(self):
        self.assertEqual(tie_part1_line11_to_part2_line30a(Decimal("885.00"), "885.00"), [])

    def test_part1_line11_mismatch_names_lines(self):
        diags = tie_part1_line11_to_part2_line30a(Decimal("885.00"), "800.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].form, "Schedule M-3")
        self.assertEqual(diags[0].line, "Part I 11 / Part II 30(a)")

    def test_part2_line30d_ties_to_page1_line28(self):
        self.assertEqual(tie_part2_line30d_to_page1_line28(Decimal("500.00"), "500.00"), [])

    def test_part2_line30d_mismatch_names_page1_line28(self):
        diags = tie_part2_line30d_to_page1_line28(Decimal("500.00"), "499.00")
        self.assertEqual(diags[0].line, "Part II 30(d) / Form 1120 page 1 line 28")

    def test_malformed_tie_amount_is_a_targeted_diagnostic(self):
        with self.assertRaises(DiagnosticError) as ctx:
            tie_part1_line11_to_part2_line30a(Decimal("885.00"), "885.001")
        self.assertEqual(ctx.exception.diagnostic.line, "Part II 30(a)")


if __name__ == "__main__":
    unittest.main()
