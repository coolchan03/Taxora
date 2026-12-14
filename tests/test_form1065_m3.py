import unittest
from decimal import Decimal

from taxora.form1065_m3 import (part1_income_reconciliation, part1_line12_entity_totals,
                                tie_part1_line11_to_return)


BASE = {
    "line4a_worldwide_income": "1200000",
    "line5a_foreign_entity_income": "100000",
    "line5b_foreign_entity_loss": "30000",
    "line6a_us_entity_income": "50000",
    "line6b_us_entity_loss": "20000",
    "line7a_other_foreign_disregarded_income_loss": "10000",
    "line7b_other_us_disregarded_income_loss": "-5000",
    "line8_consolidation_adjustments": "12000",
    "line9_period_adjustment": "-7000",
    "line10_other_adjustments": "0",
    "reported_line11": "1110000",
    "supporting_statements_confirmed": True,
}


class Form1065M3PartITests(unittest.TestCase):
    def test_lines_5_through_11_signs_and_hand_calculation(self):
        result = part1_income_reconciliation(**BASE)
        lines = result["lines"]
        self.assertEqual(lines["5"], Decimal("-70000.00"))
        self.assertEqual(lines["6"], Decimal("-30000.00"))
        self.assertEqual(lines["7"], Decimal("5000.00"))
        self.assertEqual(lines["11"], Decimal("1110000.00"))
        self.assertTrue(result["supporting_statements_required"])

    def test_mismatch_to_reported_line11_refused(self):
        values = dict(BASE, reported_line11="1110000.01")
        with self.assertRaisesRegex(ValueError, "does not match reported line 11"):
            part1_income_reconciliation(**values)

    def test_nonzero_adjustments_require_confirmed_statements(self):
        values = dict(BASE, supporting_statements_confirmed=False)
        with self.assertRaisesRegex(ValueError, "require reviewed supporting statements"):
            part1_income_reconciliation(**values)

    def test_entity_income_and_loss_amounts_are_positive_magnitudes(self):
        values = dict(BASE, line5a_foreign_entity_income="-100")
        with self.assertRaisesRegex(ValueError, "must be a positive amount"):
            part1_income_reconciliation(**values)

    def test_part1_ties_to_part2_or_analysis(self):
        self.assertEqual(tie_part1_line11_to_return("100", "100"), [])
        diagnostics = tie_part1_line11_to_return("100", "99")
        self.assertEqual(diagnostics[0].line, "Part I line 11 / Part II line 26 column (a)")

    def test_missing_lines_are_not_silently_zeroed(self):
        values = dict(BASE)
        del values["line9_period_adjustment"]
        with self.assertRaisesRegex(TypeError, "line9_period_adjustment"):
            part1_income_reconciliation(**values)

    def test_line12_totals_require_full_entity_totals_and_positive_amounts(self):
        totals = part1_line12_entity_totals(
            included_line4={"assets": "2000000", "liabilities": "900000"},
            removed_line5={"assets": "300000", "liabilities": "120000"},
            removed_line6={"assets": "0", "liabilities": "0"},
            included_line7={"assets": "40000", "liabilities": "10000"})
        self.assertEqual(totals["lines"]["12a"]["assets"], Decimal("2000000.00"))
        self.assertEqual(totals["lines"]["12d"]["liabilities"], Decimal("10000.00"))
        with self.assertRaisesRegex(ValueError, "positive amount"):
            part1_line12_entity_totals(
                included_line4={"assets": "-1", "liabilities": "0"},
                removed_line5={"assets": "0", "liabilities": "0"},
                removed_line6={"assets": "0", "liabilities": "0"},
                included_line7={"assets": "0", "liabilities": "0"})

    def test_line12_requires_each_of_the_four_groups(self):
        with self.assertRaisesRegex(ValueError, "12c"):
            part1_line12_entity_totals(
                included_line4={"assets": "0", "liabilities": "0"},
                removed_line5={"assets": "0", "liabilities": "0"},
                removed_line6={"assets": "0"},
                included_line7={"assets": "0", "liabilities": "0"})




class Form1065M3Part1QuestionTests(unittest.TestCase):
    def test_skip_pattern_and_income_statement_source(self):
        from taxora.form1065_m3 import part1_questions
        period = {"beginning": "2025-01-01", "ending": "2025-12-31"}
        r = part1_questions(line1a=True, line2=period, line3a=False, line3b=False, line4a_standard="GAAP")
        self.assertEqual(r["income_statement_source"], "SEC Form 10-K")
        r = part1_questions(line1a=False, line1b=False, line1c=True, line2=period, line3a=True, line3b=False,
                            restatement_statements_attached=True, line4a_standard="Section 704(b)")
        self.assertEqual(r["income_statement_source"], "non-tax-basis income statement")
        self.assertEqual(r["attachments"], ("Restatement statement",))
        r = part1_questions(line1a=False, line1b=False, line1c=False, line4a_standard="Tax-basis")
        self.assertTrue(r["line4a_is_books_and_records"])

    def test_refusals(self):
        from taxora.form1065_m3 import part1_questions
        period = {"beginning": "2025-01-01", "ending": "2025-12-31"}
        with self.assertRaisesRegex(ValueError, "line 1b must be left blank"):
            part1_questions(line1a=True, line1b=False, line2=period, line3a=False, line3b=False, line4a_standard="GAAP")
        with self.assertRaisesRegex(ValueError, "line 1b must be answered"):
            part1_questions(line1a=False, line4a_standard="GAAP")
        with self.assertRaisesRegex(ValueError, "lines 2 through 3b are skipped"):
            part1_questions(line1a=False, line1b=False, line1c=False, line2=period, line4a_standard="GAAP")
        with self.assertRaisesRegex(ValueError, "attached statement"):
            part1_questions(line1a=True, line2=period, line3a=False, line3b=True, line4a_standard="GAAP")
        with self.assertRaisesRegex(ValueError, "end with or within"):
            part1_questions(line1a=True, line2={"beginning": "2024-01-01", "ending": "2024-12-31"},
                            line3a=False, line3b=False, line4a_standard="GAAP")
        with self.assertRaisesRegex(ValueError, "Specify the Other"):
            part1_questions(line1a=False, line1b=False, line1c=False, line4a_standard="Other")
        with self.assertRaisesRegex(ValueError, "accounting standard must be"):
            part1_questions(line1a=False, line1b=False, line1c=False, line4a_standard="Cash")


if __name__ == "__main__":
    unittest.main()
