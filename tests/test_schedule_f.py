import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.schedule_f import FORM_SHA256, INSTRUCTIONS_SHA256, compute_accrual_method, compute_cash_method
from taxora.reference_files import reference_path


ROOT = reference_path("federal", "irs", "2025")


def input_rows():
    income = {"1a": "10000", "1b": "3000", "2": "20000", "3a": "600", "3b": "500",
              "4a": "250", "4b": "200", "5a": "0", "5b": "0", "5c": "0",
              "6a": "1200", "6b": "1000",
              "6d": "0", "7": "500", "8": "300"}
    expenses = {str(line): "0" for line in (list(range(10, 21)) + ["21a", "21b"] + list(range(22, 32))
                                            + [f"32{letter}" for letter in "abcdef"])}
    expenses.update({"10": "1000", "14": "2500", "21a": "800", "21b": "200",
                     "32f": "-300"})
    return income, expenses


class ScheduleFTests(unittest.TestCase):
    def test_cash_method_gross_income_and_expense_totals(self):
        income, expenses = input_rows()
        result = compute_cash_method(income=income, expenses=expenses)
        self.assertEqual(result["lines"]["1c"], Decimal("7000.00"))
        self.assertEqual(result["lines"]["9"], Decimal("29500.00"))
        self.assertEqual(result["lines"]["33"], Decimal("4200.00"))
        self.assertEqual(result["lines"]["34"], Decimal("25300.00"))

    def test_loss_is_returned_for_partner_level_limitations(self):
        income, expenses = input_rows()
        income = {line: "0" for line in income}
        expenses = {line: "0" for line in expenses}
        expenses["32a"] = "100"
        expenses["32f"] = "0"
        result = compute_cash_method(income=income, expenses=expenses)
        self.assertEqual(result["lines"]["34"], Decimal("-100.00"))
        self.assertEqual(result["partner_level_loss_review_required"], True)

    def test_loss_on_resold_purchased_livestock_is_allowed(self):
        income, expenses = input_rows()
        income["1a"] = "100"
        income["1b"] = "150"
        income = {line: "0" for line in income} | {"1a": "100", "1b": "150"}
        expenses = {line: "0" for line in expenses}
        result = compute_cash_method(income=income, expenses=expenses)
        self.assertEqual(result["lines"]["1c"], Decimal("-50.00"))
        self.assertEqual(result["lines"]["9"], Decimal("-50.00"))

    def test_missing_and_unknown_lines_fail_closed(self):
        income, expenses = input_rows()
        del income["8"]
        with self.assertRaisesRegex(ValueError, "Missing Schedule F"):
            compute_cash_method(income=income, expenses=expenses)
        income, expenses = input_rows()
        income["9"] = "0"
        with self.assertRaisesRegex(ValueError, "Unknown Schedule F"):
            compute_cash_method(income=income, expenses=expenses)

    def test_negative_preproductive_cost_entry_reduces_expenses(self):
        income, expenses = input_rows()
        expenses["10"] = "1000"
        expenses["32f"] = "-1200"
        result = compute_cash_method(income=income, expenses=expenses)
        self.assertEqual(result["lines"]["33"], Decimal("3300.00"))
        self.assertEqual(result["lines"]["34"], Decimal("26200.00"))

    def test_official_2025_form_and_instructions_match_source_hashes(self):
        self.assertEqual(hashlib.sha256((ROOT / "f1040sf--2025.pdf").read_bytes()).hexdigest(), FORM_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / "i1040sf--2025.pdf").read_bytes()).hexdigest(), INSTRUCTIONS_SHA256)

    def test_accrual_method_inventory_and_income_total(self):
        income = {"37": "50000", "38a": "1000", "38b": "800", "39a": "200", "39b": "200",
                  "40a": "0", "40b": "100", "40c": "100", "41": "1000", "42": "500", "43": "200",
                  "45": "10000", "46": "20000", "48": "12000"}
        expenses = {line: "0" for line in input_rows()[1]}
        expenses["14"] = "10000"
        result = compute_accrual_method(income=income, expenses=expenses, inventory_method="general")
        self.assertEqual(result["lines"]["44"], Decimal("52800.00"))
        self.assertEqual(result["lines"]["49"], Decimal("18000.00"))
        self.assertEqual(result["lines"]["50"], Decimal("34800.00"))
        self.assertEqual(result["lines"]["34"], Decimal("24800.00"))

    def test_special_inventory_method_handles_ending_inventory_excess(self):
        income = {"37": "0", "38a": "0", "38b": "0", "39a": "0", "39b": "0",
                  "40a": "0", "40b": "0", "40c": "0", "41": "0", "42": "0", "43": "0",
                  "45": "100", "46": "50", "48": "300"}
        expenses = {line: "0" for line in input_rows()[1]}
        result = compute_accrual_method(income=income, expenses=expenses,
                                        inventory_method="farm_price")
        self.assertEqual(result["lines"]["49"], Decimal("150.00"))
        self.assertEqual(result["lines"]["50"], Decimal("150.00"))

    def test_accrual_inventory_excess_rejected_under_general_method(self):
        income = {"37": "0", "38a": "0", "38b": "0", "39a": "0", "39b": "0",
                  "40a": "0", "40b": "0", "40c": "0", "41": "0", "42": "0", "43": "0",
                  "45": "100", "46": "50", "48": "300"}
        expenses = {line: "0" for line in input_rows()[1]}
        with self.assertRaisesRegex(ValueError, "ending inventory exceeds"):
            compute_accrual_method(income=income, expenses=expenses, inventory_method="general")

    def test_accrual_inventory_method_must_be_explicit_and_supported(self):
        income = {"37": "0", "38a": "0", "38b": "0", "39a": "0", "39b": "0",
                  "40a": "0", "40b": "0", "40c": "0", "41": "0", "42": "0", "43": "0",
                  "45": "0", "46": "0", "48": "0"}
        expenses = {line: "0" for line in input_rows()[1]}
        with self.assertRaisesRegex(ValueError, "inventory method must be reviewed"):
            compute_accrual_method(income=income, expenses=expenses, inventory_method={})


if __name__ == "__main__":
    unittest.main()
