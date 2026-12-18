"""Exempt-function classification tests (2025 Form 1120-H). Synthetic amounts only."""
import unittest
from decimal import Decimal

from taxora.hoa_income_classification import CATEGORIES, SOURCE, IncomeItem, classify, qualification


def item(category, amount, label="item"):
    return IncomeItem(label=label, category=category, amount=amount)


class ClassifyTests(unittest.TestCase):
    def test_residential_assessments_are_exempt_and_nonexempt_items_are_not(self):
        result = classify("residential", [
            item("assessment_residential", "900.00", "monthly dues"),
            item("nonmember_payment", "100.00", "rental of pool to outsiders"),
        ])
        self.assertEqual(result.gross_income, Decimal("1000.00"))
        self.assertEqual(result.exempt_function_income, Decimal("900.00"))
        self.assertEqual(result.nonexempt_income, Decimal("100.00"))

    def test_each_line_carries_its_instruction_citation(self):
        result = classify("residential", [item("assessment_residential", "10.00")])
        label, category, exempt, amount, citation = result.lines[0]
        self.assertTrue(exempt)
        self.assertIn("residential real estate management association", citation)
        self.assertEqual(result.source, SOURCE)

    def test_interest_on_a_sinking_fund_is_nonexempt(self):
        result = classify("condominium", [
            item("assessment_condominium", "500.00"),
            item("sinking_fund_interest", "50.00"),
        ])
        self.assertEqual(result.exempt_function_income, Decimal("500.00"))
        self.assertEqual(result.gross_income, Decimal("550.00"))

    def test_unclassified_item_is_rejected_not_guessed(self):
        with self.assertRaises(ValueError):
            classify("residential", [item("miscellaneous", "10.00")])

    def test_assessment_must_match_the_association_type(self):
        with self.assertRaises(ValueError):
            classify("timeshare", [item("assessment_residential", "10.00")])

    def test_negative_item_is_rejected(self):
        with self.assertRaises(ValueError):
            classify("residential", [item("assessment_residential", "-1.00")])

    def test_empty_list_is_rejected(self):
        with self.assertRaises(ValueError):
            classify("residential", [])

    def test_unknown_association_type_is_rejected(self):
        with self.assertRaises(ValueError):
            classify("cooperative", [item("assessment_residential", "1.00")])

    def test_every_category_has_a_citation(self):
        for name, (exempt, citation) in CATEGORIES.items():
            with self.subTest(category=name):
                self.assertTrue(citation)
                self.assertIsInstance(exempt, bool)


class QualificationTests(unittest.TestCase):
    def test_sixty_percent_test_uses_classified_exempt_income(self):
        # exempt 600 of gross 1000 meets Item B; expenditures 900 of 1000 meets Item C
        _, result = qualification("residential", [
            item("assessment_residential", "600.00"),
            item("nonmember_payment", "400.00"),
        ], expenditures="1000.00", qualifying_expenditures="900.00")
        self.assertTrue(result.qualifies)

    def test_nonexempt_income_can_break_the_sixty_percent_test(self):
        _, result = qualification("residential", [
            item("assessment_residential", "599.00"),
            item("nonmember_payment", "401.00"),
        ], expenditures="1000.00", qualifying_expenditures="1000.00")
        self.assertFalse(result.gross_income_test_met)


if __name__ == "__main__":
    unittest.main()
