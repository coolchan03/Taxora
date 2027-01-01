import copy
import json
import unittest
from pathlib import Path

from taxora.aera_line_mapping import MappingError, map_trial_balance

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "aera-line-mapping-1065-2025-synthetic.json"
LEGACY = ROOT / "examples" / "aera-synthetic.json"
COMPANY = "synthetic-company-001"


def fixture():
    with FIXTURE.open(encoding="utf-8") as handle:
        return json.load(handle)


def run(data, tax_type="1065", year=2025, company=COMPANY):
    return map_trial_balance(data, selected_tax_type=tax_type,
                             expected_company_id=company, expected_tax_year=year)


def row(data, account_id):
    return next(item for item in data["trial_balance"] if item["account_id"] == account_id)


class BalancedMappingTests(unittest.TestCase):
    def test_balanced_mapping_builds_targets_without_writes(self):
        original = fixture()
        result = run(original)
        self.assertEqual(result["schema"], "aera-taxora/line-mapping-proposal/1")
        self.assertFalse(result["posted"])
        self.assertEqual(result["form"], "1065")
        self.assertEqual(result["debits"], "1500.00")
        self.assertEqual(result["credits"], "1500.00")
        targets = {(t["field"]): t for t in result["target_totals"]}
        self.assertEqual(targets["gross_receipts"]["amount"], "1500.00")
        self.assertEqual(targets["gross_receipts"]["account_ids"], ["4000"])
        self.assertEqual(targets["gross_receipts"]["source_split_ids"], ["split-4000-1"])
        self.assertEqual(targets["salaries"]["amount"], "300.00")
        self.assertEqual(targets["rent"]["amount"], "200.00")
        self.assertEqual(set(targets), {"gross_receipts", "salaries", "rent"})
        self.assertEqual(original, fixture())

    def test_non_tax_buckets_are_listed_and_not_targeted(self):
        result = run(fixture())
        by_account = {item["account_id"]: item for item in result["account_mappings"]}
        self.assertTrue(by_account["1000"]["non_tax_bucket"])
        self.assertIsNone(by_account["1000"]["target"])
        self.assertEqual(by_account["1000"]["signed_balance"], "900.00")
        self.assertEqual(by_account["4000"]["signed_balance"], "-1500.00")

    def test_fingerprint_is_stable_and_changes_with_amounts(self):
        first = run(fixture())
        self.assertEqual(first["fingerprint"], run(fixture())["fingerprint"])
        self.assertRegex(first["fingerprint"], r"[0-9a-f]{64}\Z")
        changed = fixture()
        row(changed, "6200")["debit"] = "201.00"
        row(changed, "1000")["debit"] = "899.00"
        self.assertNotEqual(first["fingerprint"], run(changed)["fingerprint"])


class RefusalTests(unittest.TestCase):
    def test_unmapped_account_is_an_error_not_dropped(self):
        data = fixture()
        del row(data, "6100")["account_group"]
        with self.assertRaisesRegex(MappingError, "6100.*unmapped"):
            run(data)

    def test_unknown_group_is_an_error(self):
        data = fixture()
        row(data, "6100")["account_group"] = "made_up_group"
        with self.assertRaisesRegex(MappingError, "not in the reviewed"):
            run(data)

    def test_split_mapping_of_one_account_is_refused(self):
        data = fixture()
        row(data, "6100")["account_group"] = ["wages", "repairs"]
        with self.assertRaisesRegex(MappingError, "exactly one group"):
            run(data)

    def test_per_row_tax_mapping_is_refused(self):
        data = fixture()
        row(data, "6100")["tax_mapping"] = {"form": "1065", "field": "salaries", "normal_balance": "debit"}
        with self.assertRaisesRegex(MappingError, "per-row tax_mapping"):
            run(data)

    def test_wrong_tax_type_rejected(self):
        data = fixture()
        with self.assertRaisesRegex(MappingError, "declares tax type"):
            run(data, tax_type="1120")
        with self.assertRaisesRegex(MappingError, "Unsupported selected tax type"):
            run(fixture(), tax_type="1040")

    def test_group_from_another_tax_type_is_unmapped(self):
        with self.assertRaisesRegex(MappingError, "partnership_ordinary_income"):
            data = fixture()
            data.pop("tax_type")
            row(data, "4000")["account_group"] = "partnership_ordinary_income"
            run(data, tax_type="schedule-c")

    def test_sign_flip_is_refused(self):
        data = {
            "schema_version": "aera-taxora/1.0", "export_id": "export-flip", "company_id": COMPANY,
            "tax_year": 2025, "currency": "USD", "accounting_basis": "accrual",
            "source_revision": "book-revision-2025-flip",
            "trial_balance": [
                {"account_id": "4000", "account_group": "gross_receipts", "debit": "100.00", "credit": "0.00",
                 "source_split_ids": ["split-flip-1"], "tax_mapping": None},
                {"account_id": "1000", "account_group": "balance_sheet_asset", "debit": "0.00", "credit": "100.00",
                 "source_split_ids": ["split-flip-2"], "tax_mapping": None},
            ],
        }
        with self.assertRaisesRegex(MappingError, "Sign flip"):
            run(data)

    def test_contra_balances_outside_the_tax_lines_are_kept_for_review(self):
        data = {
            "schema_version": "aera-taxora/1.0", "export_id": "export-contra", "company_id": COMPANY,
            "tax_year": 2025, "currency": "USD", "accounting_basis": "accrual",
            "source_revision": "book-revision-2025-contra",
            "trial_balance": [
                {"account_id": "1500", "account_group": "balance_sheet_asset", "debit": "900.00", "credit": "0.00",
                 "source_split_ids": ["c1"], "tax_mapping": None},
                {"account_id": "1510", "account_group": "balance_sheet_asset", "debit": "0.00", "credit": "400.00",
                 "source_split_ids": ["c2"], "tax_mapping": None},
                {"account_id": "3900", "account_group": "balance_sheet_equity", "debit": "100.00", "credit": "0.00",
                 "source_split_ids": ["c3"], "tax_mapping": None},
                {"account_id": "4000", "account_group": "gross_receipts", "debit": "0.00", "credit": "600.00",
                 "source_split_ids": ["c4"], "tax_mapping": None},
            ],
        }
        proposal = run(data)
        signed = {m["account_id"]: m["signed_balance"] for m in proposal["account_mappings"]}
        self.assertEqual((signed["1510"], signed["3900"]), ("-400.00", "100.00"))
        contra = [d for d in proposal["diagnostics"] if d["code"] == "OPPOSITE_SIDE_BALANCE"]
        self.assertEqual([d["account_id"] for d in contra], ["1510", "3900"])
        self.assertEqual(sum(float(t["amount"]) for t in proposal["target_totals"]), 600)

    def test_wrong_year_rejected(self):
        with self.assertRaisesRegex(ValueError, "year"):
            run(fixture(), year=2024)

    def test_wrong_company_rejected(self):
        with self.assertRaisesRegex(ValueError, "company"):
            run(fixture(), company="other-company")

    def test_legacy_example_has_no_groups_and_is_refused(self):
        with LEGACY.open(encoding="utf-8") as handle:
            legacy = json.load(handle)
        with self.assertRaisesRegex(MappingError, "unmapped"):
            run(copy.deepcopy(legacy), year=2024)


if __name__ == "__main__":
    unittest.main()
