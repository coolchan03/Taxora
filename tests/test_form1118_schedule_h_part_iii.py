"""Form 1118 Schedule H Part III product/service damages, 2025 instructions p. 30."""
import unittest
from decimal import Decimal

from taxora.form1118_schedule_h_part_iii import compute


def request():
    return {
        "tax_year": 2025, "reviewed": True,
        "statutory_categories": ["PAS", "GEN"], "source_id": "hoa-part3-2025",
        "claims": [{
            "claim_id": "product-claim-1", "claim_type": "product_service_sales",
            "income_class": "2025 product A sales and service receipts",
            "expense": "1000", "gross_income_by_group": {
                "PAS": "2000", "GEN": "1000", "US": "5000"},
            "source_id": "settlement-ledger-1",
            "gross_income_source_id": "product-a-sales-by-source", "reviewed": True,
        }],
    }


class Form1118ScheduleHPartIIITests(unittest.TestCase):
    def test_product_claim_allocates_by_relevant_class_gross_income(self):
        result = compute(request(), statutory_categories={"PAS", "GEN"})
        self.assertEqual(result["foreign_deductions_by_category"], {
            "PAS": Decimal("250.00"), "GEN": Decimal("125.00")})
        self.assertEqual(result["deductions_by_group"], {
            "PAS": Decimal("250.00"), "GEN": Decimal("125.00"), "US": Decimal("625.00")})
        self.assertEqual(sum(result["deductions_by_group"].values()), Decimal("1000.00"))

    def test_allocations_reconcile_claim_expenses_and_zero_income_groups_get_nothing(self):
        data = request()
        data["claims"][0]["expense"] = "1"
        data["claims"][0]["gross_income_by_group"] = {"PAS": "1", "GEN": "1", "US": "0"}
        result = compute(data, statutory_categories={"PAS", "GEN"})
        self.assertEqual(result["deductions_by_group"]["US"], Decimal("0.00"))
        self.assertEqual(sum(result["deductions_by_group"].values()), Decimal("1.00"))

    def test_reviewed_officer_compensation_method_splits_section_245a_expense(self):
        data = request()
        data["claims"] = [{
            "claim_id": "officer-comp-1", "claim_type": "officers_compensation",
            "income_class": "all gross income supported by officer services",
            "expense": "1000", "gross_income_by_group": {
                "PAS": "2000", "GEN": "1000", "US": "5000"},
            "section_245a_gross_income_by_group": {
                "PAS": "500", "GEN": "0", "US": "2500"},
            "reasonable_method_reviewed": True,
            "source_id": "payroll-ledger-1", "gross_income_source_id": "gross-income-1",
            "reviewed": True,
        }]
        result = compute(data, statutory_categories={"PAS", "GEN"})
        self.assertEqual(result["section_245a_deductions"], Decimal("375.00"))
        self.assertEqual(result["schedule_b_line8b_adjustment"], Decimal("-375.00"))
        self.assertEqual(result["foreign_deductions_by_category"], {
            "PAS": Decimal("187.50"), "GEN": Decimal("125.00")})
        self.assertEqual(result["deductions_by_group"], {
            "PAS": Decimal("187.50"), "GEN": Decimal("125.00"), "US": Decimal("312.50")})
        self.assertEqual(result["form_lines"]["2"]["US"]["section_245a"], Decimal("312.50"))
        self.assertEqual(result["form_lines"]["1"]["officers_compensation"], Decimal("1000.00"))
        self.assertEqual(sum(result["deductions_by_group"].values())
                         + result["section_245a_deductions"], Decimal("1000.00"))

    def test_officer_compensation_requires_reasonable_method_and_bounded_dividend_basis(self):
        data = request()
        claim = data["claims"][0]
        claim.update({"claim_type": "officers_compensation",
                      "section_245a_gross_income_by_group": {"PAS": "2001", "GEN": "0", "US": "0"},
                      "reasonable_method_reviewed": True})
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            compute(data, statutory_categories={"PAS", "GEN"})
        claim["section_245a_gross_income_by_group"] = {"PAS": "0", "GEN": "0", "US": "0"}
        claim["reasonable_method_reviewed"] = False
        with self.assertRaisesRegex(ValueError, "reasonable officer-compensation"):
            compute(data, statutory_categories={"PAS", "GEN"})

    def test_refuses_unreviewed_wrong_class_missing_groups_and_zero_income(self):
        data = request()
        data["claims"][0]["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "reviewed class and source"):
            compute(data, statutory_categories={"PAS", "GEN"})
        data = request()
        data["claims"][0]["claim_type"] = "investor_lawsuit"
        with self.assertRaisesRegex(ValueError, "supports reviewed product/service"):
            compute(data, statutory_categories={"PAS", "GEN"})
        data = request()
        del data["claims"][0]["gross_income_by_group"]["US"]
        with self.assertRaisesRegex(ValueError, "every statutory and residual group"):
            compute(data, statutory_categories={"PAS", "GEN"})
        data = request()
        data["claims"][0]["gross_income_by_group"] = {"PAS": "0", "GEN": "0", "US": "0"}
        with self.assertRaisesRegex(ValueError, "without related gross income"):
            compute(data, statutory_categories={"PAS", "GEN"})

    def test_categories_must_match_schedule_a_and_expense_must_be_nonnegative(self):
        with self.assertRaisesRegex(ValueError, "must match Schedule A"):
            compute(request(), statutory_categories={"PAS"})
        data = request()
        data["claims"][0]["expense"] = "-1"
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            compute(data, statutory_categories={"PAS", "GEN"})


if __name__ == "__main__":
    unittest.main()
