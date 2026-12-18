"""Source-backed Form 1065 line 7 statement arithmetic; synthetic amounts only."""
import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.form1065_other_income import compute_line7
from taxora.reference_files import reference_path

IRS_ROOT = reference_path("federal", "irs", "2025")


def item(**changes):
    row = {"description": "Interest on trade receivables", "income_type": "business_interest",
           "source_reference": "synthetic-ledger:AR-INT-01", "amount": "125.50",
           "trade_or_business": True, "included_lines_1_to_6": False}
    row.update(changes)
    return row


class Form1065OtherIncomeTests(unittest.TestCase):
    def test_2025_form_and_instruction_sources_are_pinned(self):
        self.assertEqual(hashlib.sha256((IRS_ROOT / "f1065--2025.pdf").read_bytes()).hexdigest(),
                         "0f19f556e12ef53c41ba27e5930b4373103f3abcf64693c4ea686451b2a8f56f")
        self.assertEqual(hashlib.sha256((IRS_ROOT / "i1065--2025.pdf").read_bytes()).hexdigest(),
                         "f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786")

    def test_computes_line7_and_required_type_amount_statement(self):
        result = compute_line7(items=[item(), item(description="Insurance recovery",
            income_type="insurance_proceeds", source_reference="synthetic-ledger:INS-02",
            amount="74.50")])
        self.assertEqual(result["line7"], Decimal("200.00"))
        self.assertEqual(len(result["statement"]), 2)
        self.assertEqual(result["statement"][0]["description"], "Interest on trade receivables")

    def test_negative_other_income_is_supported(self):
        result = compute_line7(items=[item(income_type="bad_debt_recovery_reversal", amount="-20.00")])
        self.assertEqual(result["line7"], Decimal("-20.00"))

    def test_line7_rejects_amounts_already_included_on_lines_1_to_6(self):
        with self.assertRaisesRegex(ValueError, "lines 1 through 6"):
            compute_line7(items=[item(included_lines_1_to_6=True)])

    def test_line7_rejects_nonbusiness_income(self):
        with self.assertRaisesRegex(ValueError, "trade or business"):
            compute_line7(items=[item(trade_or_business=False)])

    def test_missing_type_description_or_source_is_refused(self):
        for field in ("income_type", "description", "source_reference"):
            row = item()
            del row[field]
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Missing"):
                compute_line7(items=[row])

    def test_unknown_fields_and_duplicate_source_refs_are_refused(self):
        with self.assertRaisesRegex(ValueError, "Unknown"):
            compute_line7(items=[item(unreviewed="50")])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compute_line7(items=[item(), item(description="Recovery")])


if __name__ == "__main__":
    unittest.main()
