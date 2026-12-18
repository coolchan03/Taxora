import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.form1120s_other_income import compute_line5
from taxora.reference_files import reference_path

IRS_ROOT = reference_path("federal", "irs", "2025")


def item(**changes):
    row = {"description": "Interest on trade receivables", "income_type": "business_interest",
           "source_reference": "synthetic-ledger:AR-INT-01", "amount": "125.50",
           "trade_or_business": True, "included_lines_1_to_4": False}
    row.update(changes)
    return row


class Form1120SOtherIncomeTests(unittest.TestCase):
    def test_2025_form_and_instruction_sources_are_pinned(self):
        self.assertEqual(hashlib.sha256((IRS_ROOT / "f1120s--2025.pdf").read_bytes()).hexdigest(),
                         "c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d")
        self.assertEqual(hashlib.sha256((IRS_ROOT / "i1120s--2025.pdf").read_bytes()).hexdigest(),
                         "eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2")

    def test_line5_sum_and_statement(self):
        result = compute_line5(items=[item(), item(description="Insurance proceeds",
            income_type="taxable_insurance_proceeds", source_reference="synthetic-ledger:INS-2",
            amount="74.50")])
        self.assertEqual(result["line5"], Decimal("200.00"))
        self.assertEqual(len(result["statement"]), 2)

    def test_losses_supported(self):
        self.assertEqual(compute_line5(items=[item(amount="-20.00")])["line5"], Decimal("-20.00"))

    def test_preceding_lines_and_nonbusiness_entries_refused(self):
        with self.assertRaisesRegex(ValueError, "lines 1 through 4"):
            compute_line5(items=[item(included_lines_1_to_4=True)])
        with self.assertRaisesRegex(ValueError, "trade or business"):
            compute_line5(items=[item(trade_or_business=False)])

    def test_bad_or_duplicate_source_and_unknown_fields_refused(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compute_line5(items=[item(), item(description="second")])
        with self.assertRaisesRegex(ValueError, "Unknown"):
            compute_line5(items=[item(extra=True)])
        with self.assertRaisesRegex(ValueError, "Missing"):
            compute_line5(items=[{"amount": "1.00"}])


if __name__ == "__main__":
    unittest.main()
