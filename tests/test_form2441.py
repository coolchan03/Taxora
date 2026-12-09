"""Form 2441 (2025) Part II credit lines 3-11 from the printed form structure. Synthetic values.

OpenTaxSolver's Form 2441 example could not be run to completion in this environment (its
input file fails to parse once the Schedule SE import is removed), so this module is checked
against hand arithmetic from the printed lines, not an OpenTaxSolver output file."""
import unittest

from taxora.form2441 import credit, decimal_for_agi, review_record, Form2441Error


class Form2441Credit(unittest.TestCase):
    def test_review_record_normalizes_part_two(self):
        result = review_record({"part2": {"qualified_expenses": "100.00", "qualifying_persons": 1,
                                            "earned_income": "200.00", "agi": "1000.00", "tax_limit": "50.00"}})
        self.assertEqual(result["part2"]["11"], "35.00")

    def test_review_record_refuses_unknown_section(self):
        with self.assertRaises(Form2441Error):
            review_record({"part4": {}})

    def test_two_persons_cap_6000_and_top_rate(self):
        # Expenses 5555.00 under the 6000 cap; earned income 48736.23; AGI 57985.65 is over 43000 -> 0.20
        r = credit(qualified_expenses="5555.00", qualifying_persons=2, earned_income="48736.23",
                   agi="57985.65", tax_limit="2000.00")
        self.assertEqual(r["3"], "5555.00")
        self.assertEqual(r["6"], "5555.00")
        self.assertEqual(r["8"], "0.20")
        self.assertEqual(r["9a"], "1111.00")
        self.assertEqual(r["11"], "1111.00")

    def test_one_person_cap_3000(self):
        r = credit(qualified_expenses="5555.00", qualifying_persons=1, earned_income="48736.23",
                   agi="57985.65", tax_limit="2000.00")
        self.assertEqual(r["3"], "3000.00")
        self.assertEqual(r["9a"], "600.00")

    def test_credit_limited_by_tax_limit(self):
        r = credit(qualified_expenses="5555.00", qualifying_persons=2, earned_income="48736.23",
                   agi="57985.65", tax_limit="500.00")
        self.assertEqual(r["9c"], "1111.00")
        self.assertEqual(r["11"], "500.00")

    def test_lowest_earned_income_limits_line6(self):
        r = credit(qualified_expenses="5555.00", qualifying_persons=2, earned_income="2000.00",
                   agi="10000.00", tax_limit="9999.00")
        self.assertEqual(r["6"], "2000.00")
        self.assertEqual(r["8"], "0.35")
        self.assertEqual(r["9a"], "700.00")

    def test_joint_uses_lower_spouse_earned_income(self):
        r = credit(qualified_expenses="5555.00", qualifying_persons=2, earned_income="48736.23",
                   spouse_earned_income="1500.00", agi="57985.65", tax_limit="9999.00")
        self.assertEqual(r["5"], "1500.00")
        self.assertEqual(r["6"], "1500.00")

    def test_rate_band_edges(self):
        self.assertEqual(decimal_for_agi(__import__("decimal").Decimal("15000")), __import__("decimal").Decimal("0.35"))
        self.assertEqual(decimal_for_agi(__import__("decimal").Decimal("15000.01")), __import__("decimal").Decimal("0.34"))
        self.assertEqual(decimal_for_agi(__import__("decimal").Decimal("43001")), __import__("decimal").Decimal("0.20"))


class Form2441Refusals(unittest.TestCase):
    def test_missing_tax_limit_has_no_default(self):
        with self.assertRaises(TypeError):
            credit(qualified_expenses="5555.00", qualifying_persons=2, earned_income="1.00", agi="1.00")

    def test_negative_expense_refused(self):
        with self.assertRaises(Form2441Error):
            credit(qualified_expenses="-1.00", qualifying_persons=2, earned_income="1.00",
                   agi="1.00", tax_limit="1.00")

    def test_zero_qualifying_persons_refused(self):
        with self.assertRaises(Form2441Error):
            credit(qualified_expenses="1.00", qualifying_persons=0, earned_income="1.00",
                   agi="1.00", tax_limit="1.00")


if __name__ == "__main__":
    unittest.main()
