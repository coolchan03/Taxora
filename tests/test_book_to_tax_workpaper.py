"""Book-to-tax workpaper: tie a validated trial balance through tax-only adjustments."""
import copy
import json
import unittest
from pathlib import Path

from taxora.aera_line_mapping import map_trial_balance
from taxora.book_to_tax_workpaper import prepare, render
from taxora.diagnostics import DiagnosticError
from taxora.tax_adjustments import TaxAdjustment

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "aera-line-mapping-1065-2025-synthetic.json"
COMPANY = "synthetic-company-001"


def proposal():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return map_trial_balance(data, selected_tax_type="1065", expected_company_id=COMPANY,
                             expected_tax_year=2025)


class BookToTaxWorkpaperTests(unittest.TestCase):
    def test_tie_out_without_adjustments_is_unchanged(self):
        p = proposal()
        result = prepare(p)
        self.assertEqual(result["schema"], "taxora/book-to-tax-workpaper/1")
        self.assertFalse(result["posted"])
        self.assertEqual(result["status"], "review_required")
        rows = {row["field"]: row for row in result["target_totals"]}
        self.assertEqual(rows["gross_receipts"]["book_amount"], "1500.00")
        self.assertEqual(rows["gross_receipts"]["tax_amount"], "1500.00")
        self.assertEqual(rows["gross_receipts"]["adjustments_amount"], "0.00")
        self.assertEqual(rows["rent"]["account_ids"], ["6200"])
        buckets = {row["bucket"]: row for row in result["non_tax_buckets"]}
        self.assertEqual(buckets["balance_sheet_asset"]["book_amount"], "900.00")
        self.assertEqual(buckets["owner_distributions"]["book_amount"], "100.00")

    def test_adjustment_changes_tax_view_only(self):
        p = proposal()
        snapshot = copy.deepcopy(p)
        adjustments = [
            TaxAdjustment("adj-meals", "6200", "-50.00", "Meals disallowance test: reduce rent account by 50.00"),
            TaxAdjustment("adj-wages", "6100", "25.00", "Add back a wage accrual test"),
        ]
        result = prepare(p, adjustments)
        self.assertEqual(p, snapshot)  # the proposal and books are read-only
        rows = {row["field"]: row for row in result["target_totals"]}
        self.assertEqual(rows["rent"]["book_amount"], "200.00")
        self.assertEqual(rows["rent"]["adjustments_amount"], "-50.00")
        self.assertEqual(rows["rent"]["tax_amount"], "150.00")
        self.assertEqual(rows["salaries"]["book_amount"], "300.00")
        self.assertEqual(rows["salaries"]["adjustments_amount"], "25.00")
        self.assertEqual(rows["salaries"]["tax_amount"], "325.00")
        self.assertEqual(len(result["adjustments"]), 2)
        meals = next(row for row in result["adjustments"] if row["adjustment_id"] == "adj-meals")
        self.assertEqual(meals["tax_line_change"], "-50.00")
        self.assertEqual(meals["account_group"], "rent")

    def test_fingerprint_is_stable_and_changes_with_adjustment(self):
        p = proposal()
        first = prepare(p)
        self.assertEqual(first["fingerprint"], prepare(p)["fingerprint"])
        self.assertEqual(len(first["fingerprint"]), 64)
        adjusted = prepare(p, [TaxAdjustment("a1", "6100", "10.00", "test change")])
        self.assertNotEqual(first["fingerprint"], adjusted["fingerprint"])

    def test_unknown_account_and_non_tax_bucket_are_refused(self):
        p = proposal()
        with self.assertRaisesRegex(DiagnosticError, "unknown account"):
            prepare(p, [TaxAdjustment("a1", "9999", "10.00", "no such account")])
        with self.assertRaisesRegex(DiagnosticError, "non-tax bucket"):
            prepare(p, [TaxAdjustment("a1", "1000", "10.00", "balance sheet is not a tax line")])

    def test_bad_adjustment_entries_are_refused(self):
        p = proposal()
        with self.assertRaisesRegex(DiagnosticError, "unique"):
            prepare(p, [TaxAdjustment("dup", "6100", "1.00", "one"),
                        TaxAdjustment("dup", "6200", "1.00", "two")])
        with self.assertRaisesRegex(DiagnosticError, "description"):
            prepare(p, [TaxAdjustment("a1", "6100", "1.00", "  ")])
        with self.assertRaisesRegex(DiagnosticError, "invalid amount"):
            prepare(p, [TaxAdjustment("a1", "6100", "1.234", "too many cents")])
        with self.assertRaisesRegex(DiagnosticError, "TaxAdjustment"):
            prepare(p, [{"adjustment_id": "a1"}])
        with self.assertRaisesRegex(DiagnosticError, "list"):
            prepare(p, "not a list")

    def test_negative_tax_line_after_adjustment_is_refused(self):
        p = proposal()
        with self.assertRaisesRegex(DiagnosticError, "becomes negative"):
            prepare(p, [TaxAdjustment("a1", "6200", "-250.00", "more than the account balance")])

    def test_tampered_or_wrong_proposal_is_refused(self):
        p = proposal()
        p["posted"] = True
        with self.assertRaisesRegex(DiagnosticError, "posted"):
            prepare(p)
        p = proposal()
        p["target_totals"][0]["amount"] = "1500.01"
        with self.assertRaisesRegex(DiagnosticError, "Book account balances give"):
            prepare(p)
        p = proposal()
        p["target_totals"] = p["target_totals"][:-1]
        with self.assertRaisesRegex(DiagnosticError, "do not match"):
            prepare(p)
        p = proposal()
        p["debits"] = "1499.00"
        with self.assertRaisesRegex(DiagnosticError, "does not balance"):
            prepare(p)
        with self.assertRaisesRegex(DiagnosticError, "proposal"):
            prepare({"schema": "other"})

    def test_render_contains_lines_and_review_warning(self):
        p = proposal()
        text = render(prepare(p, [TaxAdjustment("adj-1", "6200", "-50.00", "Reviewed reduction")]))
        self.assertIn("BOOK-TO-TAX WORKPAPER (review only; not posted; not for filing)", text)
        self.assertIn("Tax lines", text)
        self.assertIn("1065 | rent | 200.00 | -50.00 | 150.00", text)
        self.assertIn("Reviewed reduction", text)
        self.assertIn("balance_sheet_asset: 900.00", text)
        with self.assertRaisesRegex(DiagnosticError, "prepare"):
            render({"schema": "other"})


if __name__ == "__main__":
    unittest.main()
