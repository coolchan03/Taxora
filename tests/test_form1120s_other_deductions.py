import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.form1120s_other_deductions import compute_line20
from taxora.reference_files import reference_path

IRS_ROOT = reference_path("federal", "irs", "2025")


def item(**changes):
    row = {"description": "Legal and professional fees", "deduction_type": "professional_fees",
           "source_reference": "synthetic-ledger:LEGAL-01", "amount": "800.00",
           "allowable_trade_or_business": True, "reported_elsewhere": False}
    row.update(changes)
    return row


class Form1120SOtherDeductionsTests(unittest.TestCase):
    def test_2025_form_and_instruction_sources_are_pinned(self):
        self.assertEqual(hashlib.sha256((IRS_ROOT / "f1120s--2025.pdf").read_bytes()).hexdigest(),
                         "c4b7cae7f2283a2e3225523ea001a710109fee34aad909461421025b287cd18d")
        self.assertEqual(hashlib.sha256((IRS_ROOT / "i1120s--2025.pdf").read_bytes()).hexdigest(),
                         "eab655cff9226dbc6d80213350bac050009ba90daf621c182d31c541bc62c3f2")

    def test_computes_explicit_type_amount_statement(self):
        result = compute_line20(items=[item(), item(description="Utilities", deduction_type="utilities",
            source_reference="synthetic-ledger:UTIL-02", amount="1200.00")])
        self.assertEqual(result["line20"], Decimal("2000.00"))
        self.assertEqual(len(result["statement"]), 2)

    def test_negative_section_481_adjustment_allowed(self):
        self.assertEqual(compute_line20(items=[item(deduction_type="negative_section_481_adjustment",
            amount="-50.00")])["line20"], Decimal("-50.00"))

    def test_unallowable_and_elsewhere_reported_items_refused(self):
        with self.assertRaisesRegex(ValueError, "allowable trade or business"):
            compute_line20(items=[item(allowable_trade_or_business=False)])
        with self.assertRaisesRegex(ValueError, "reported elsewhere"):
            compute_line20(items=[item(reported_elsewhere=True)])

    def test_duplicate_or_incomplete_rows_refused(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compute_line20(items=[item(), item(description="second")])
        with self.assertRaisesRegex(ValueError, "Missing"):
            compute_line20(items=[{"amount": "1.00"}])


if __name__ == "__main__":
    unittest.main()
