"""Schedule M-3 (Form 1120) Part I line 11 and Part II line 30 ties. Synthetic amounts only.

Printed notes (Schedule M-3 2025, pdftotext of irs.gov/pub/irs-pdf/f1120sm3.pdf):
  Part I line 11 = combine lines 4 through 10.
  Part I line 11 must equal Part II line 30 column (a) (or Schedule M-1 line 1).
  Part II line 30 column (d) must equal Form 1120 page 1 line 28.
"""
import unittest
from decimal import Decimal

from taxora.schedule_m3 import (
    calculate_part2_summary,
    calculate_part2_income_total,
    calculate_part3_expense_total,
    part1_line11,
    tie_part1_line11_to_part2_line30a,
    tie_part2_line30d_to_page1_line28,
)
from taxora.diagnostics import DiagnosticError


class ScheduleM3Tests(unittest.TestCase):
    def test_part3_line39_combines_expense_lines_1_through_38_by_column(self):
        lines = {
            str(number): {"a": "1.00", "b": "2.00", "c": "3.00", "d": "4.00"}
            for number in range(1, 39)
        }
        lines["12"] = {"a": "5.00", "b": "-2.00", "c": "0.00", "d": "1.00"}
        self.assertEqual(calculate_part3_expense_total(lines), {
            "a": Decimal("42.00"), "b": Decimal("72.00"),
            "c": Decimal("111.00"), "d": Decimal("149.00"),
        })

    def test_part3_line39_requires_all_lines_and_columns(self):
        with self.assertRaises(DiagnosticError) as ctx:
            calculate_part3_expense_total({"1": {"a": "0", "b": "0", "c": "0", "d": "0"}})
        self.assertEqual(ctx.exception.diagnostic.line, "Part III line 2")

    def test_part2_line26_combines_income_lines_1_through_25_by_column(self):
        lines = {
            str(number): {"a": "1.00", "b": "2.00", "c": "3.00", "d": "4.00"}
            for number in range(1, 26)
        }
        lines["17"] = {"a": "-10.00", "b": "0.00", "c": "0.00", "d": "-10.00"}
        self.assertEqual(calculate_part2_income_total(lines), {
            "a": Decimal("14.00"), "b": Decimal("48.00"),
            "c": Decimal("72.00"), "d": Decimal("86.00"),
        })

    def test_part2_line26_requires_every_line_and_four_columns(self):
        with self.assertRaises(DiagnosticError) as ctx:
            calculate_part2_income_total({"1": {"a": "0", "b": "0", "c": "0", "d": "0"}})
        self.assertEqual(ctx.exception.diagnostic.line, "Part II line 2")

    def test_part2_summary_computes_lines_29a_and_30_and_reconciles(self):
        result = calculate_part2_summary(
            line26={"a": "1200.00", "b": "100.00", "c": "0.00", "d": "1300.00"},
            line27={"a": "-300.00", "b": "-50.00", "c": "-25.00", "d": "-400.00"},
            line28={"a": "50.00", "b": "0.00", "c": "0.00", "d": "50.00"},
            part1_line11="950.00", page1_line28="950.00",
        )
        self.assertEqual(result["line29a"], {"a": Decimal("950.00"),
                         "b": Decimal("50.00"), "c": Decimal("-25.00"),
                         "d": Decimal("950.00")})
        self.assertEqual(result["line30"], result["line29a"])

    def test_part2_summary_requires_all_columns_and_line28_no_difference(self):
        with self.assertRaises(DiagnosticError):
            calculate_part2_summary(
                line26={"a": "0", "b": "0", "c": "0"},
                line27={"a": "0", "b": "0", "c": "0", "d": "0"},
                line28={"a": "0", "b": "1", "c": "0", "d": "0"},
                part1_line11="0", page1_line28="0",
            )
        with self.assertRaises(DiagnosticError) as ctx:
            calculate_part2_summary(
                line26={"a": "0", "b": "0", "c": "0", "d": "0"},
                line27={"a": "0", "b": "0", "c": "0", "d": "0"},
                line28={"a": "0", "b": "1", "c": "0", "d": "0"},
                part1_line11="0", page1_line28="0",
            )
        self.assertEqual(ctx.exception.diagnostic.line, "Part II line 28")

    def test_part2_summary_rejects_book_or_taxable_income_mismatch(self):
        common = {
            "line26": {"a": "100.00", "b": "0.00", "c": "0.00", "d": "100.00"},
            "line27": {"a": "-100.00", "b": "0.00", "c": "0.00", "d": "-100.00"},
            "line28": {"a": "0.00", "b": "0.00", "c": "0.00", "d": "0.00"},
        }
        with self.assertRaises(DiagnosticError) as book_error:
            calculate_part2_summary(**common, part1_line11="1.00", page1_line28="0.00")
        self.assertEqual(book_error.exception.diagnostic.line, "Part I 11 / Part II 30(a)")
        with self.assertRaises(DiagnosticError) as tax_error:
            calculate_part2_summary(**common, part1_line11="0.00", page1_line28="1.00")
        self.assertEqual(tax_error.exception.diagnostic.line,
                         "Part II 30(d) / Form 1120 page 1 line 28")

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
