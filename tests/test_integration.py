import copy
import unittest
from taxora.integration import prepare_import, ImportConflict
from taxora.diagnostics import DiagnosticError

def payload():
    return {"schema_version": "aera-taxora/1.0", "export_id": "export-001",
        "company_id": "synthetic-company-001", "tax_year": 2024,
        "currency": "USD", "accounting_basis": "accrual",
        "source_revision": "book-revision-7",
        "trial_balance": [
            {"account_id": "cash", "debit": "1000.10", "credit": "0",
             "source_split_ids": ["split-cash-1"], "tax_mapping": None},
            {"account_id": "interest", "debit": "0", "credit": "1000.10",
             "source_split_ids": ["split-interest-1"],
             "tax_mapping": {"form": "1120-H", "field": "interest", "normal_balance": "credit"}},
        ],
        "assets": [], "vehicles": [], "payroll": [], "ownership": []}

def prepare(data, **kwargs):
    return prepare_import(data, expected_company_id="synthetic-company-001",
                          expected_tax_year=2024, **kwargs)

class IntegrationTests(unittest.TestCase):
    def test_balanced_proposal_retains_exact_source(self):
        original = payload()
        result = prepare(original)
        self.assertEqual(result["debits"], "1000.10")
        self.assertEqual(result["credits"], "1000.10")
        proposed = result["proposed_inputs"][0]
        self.assertEqual(proposed["amount"], "1000.10")
        self.assertEqual(proposed["source_split_ids"], ["split-interest-1"])
        self.assertEqual(result["status"], "review_required")
        self.assertFalse(result["posted"])
        self.assertEqual(original, payload())
    def test_wrong_company_or_year_rejected(self):
        for field, value in (("company_id", "other"), ("tax_year", 2023), ("tax_year", 2009),
                             ("currency", "EUR"), ("schema_version", "unknown")):
            data = payload(); data[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(DiagnosticError):
                prepare(data)
    def test_unbalanced_trial_balance_rejected(self):
        data = payload(); data["trial_balance"][0]["debit"] = "1000.11"
        with self.assertRaises(ValueError):
            prepare(data)
    def test_float_and_duplicate_source_rejected(self):
        data = payload(); data["trial_balance"][0]["debit"] = 1000.10
        with self.assertRaises(ValueError):
            prepare(data)
        data = payload(); data["trial_balance"][1]["source_split_ids"] = ["split-cash-1"]
        with self.assertRaises(ValueError):
            prepare(data)
    def test_repeat_and_changed_content_conflict(self):
        data = payload(); first = prepare(data)
        seen = {first["import_key"]: first["content_digest"]}
        repeated = prepare(data, previous_imports=seen)
        self.assertEqual(repeated["status"], "duplicate")
        self.assertEqual(repeated["proposed_inputs"], [])
        data["trial_balance"][0]["debit"] = "2000"
        data["trial_balance"][1]["credit"] = "2000"
        with self.assertRaises(ImportConflict) as ctx:
            prepare(data, previous_imports=seen)
        self.assertEqual(ctx.exception.diagnostic.line, "export identity")
    def test_same_content_new_export_id_stays_duplicate(self):
        data = payload(); first = prepare(data)
        data["export_id"] = "second-id"
        self.assertEqual(prepare(data, previous_imports={first["import_key"]: first["content_digest"]})["status"], "duplicate")
    def test_book_depreciation_is_not_posted_as_tax_depreciation(self):
        data = payload()
        data["trial_balance"][0]["tax_mapping"] = {"form": "1120-H", "field": "depreciation", "normal_balance": "debit"}
        result = prepare(data)
        self.assertNotIn("depreciation", [x["field"] for x in result["proposed_inputs"]])
        self.assertIn("BOOK_DEPRECIATION_REQUIRES_TAX_SCHEDULE", [x["code"] for x in result["diagnostics"]])
    def test_duplicate_account_ids_rejected(self):
        data = payload(); data["trial_balance"][1]["account_id"] = "cash"
        with self.assertRaises(ValueError):
            prepare(data)
    def test_nonfinite_nested_values_rejected(self):
        data = payload(); data["assets"] = [{"cost": float("nan")}]
        with self.assertRaises(ValueError):
            prepare(data)

    def test_import_shape_errors_carry_structured_diagnostics(self):
        data = payload(); data["assets"] = {"cost": "1.00"}
        with self.assertRaises(DiagnosticError) as ctx:
            prepare(data)
        self.assertEqual(ctx.exception.diagnostic.line, "assets")

        data = payload(); data["trial_balance"][0]["source_split_ids"] = ["split-interest-1"]
        with self.assertRaises(DiagnosticError) as ctx:
            prepare(data)
        self.assertEqual(ctx.exception.diagnostic.line, "Source split ID")
    def test_source_revision_and_accounting_basis_required(self):
        for field in ("source_revision", "accounting_basis"):
            data = payload(); del data[field]
            with self.assertRaises(ValueError):
                prepare(data)

class SourceEnvelopeTests(unittest.TestCase):
    def test_supplied_source_envelope_survives_without_aliasing(self):
        data = payload()
        data.update(period_start="2024-07-01", period_end="2025-06-30",
                    export_metadata={"source_system": "Aera"})
        original = copy.deepcopy(data)
        result = prepare(data)
        self.assertEqual(result["source_envelope"], original)
        data["export_metadata"]["source_system"] = "changed-after-preparation"
        self.assertEqual(result["source_envelope"]["export_metadata"]["source_system"], "Aera")
        result["source_envelope"]["trial_balance"][0]["debit"] = "999"
        self.assertEqual(data["trial_balance"][0]["debit"], "1000.10")
