import copy
import unittest
from taxora.integration import prepare_import
from taxora.import_validation import validate_import_proposal
from taxora.diagnostics import DiagnosticError

TAXPAYER = "synthetic-company-001"


def payload():
    return {"schema_version": "aera-taxora/1.0", "export_id": "export-001",
        "company_id": TAXPAYER, "tax_year": 2024,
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


def proposal(data=None):
    return prepare_import(data or payload(), expected_company_id=TAXPAYER, expected_tax_year=2024)


def evidence(**overrides):
    record = {"document_id": "doc-bank-2024", "taxpayer_id": TAXPAYER, "tax_year": 2024, "page": 2}
    record.update(overrides)
    return {"split-interest-1": record}


def approval_for(result, approver="reviewer-001"):
    return {"approved_by": approver, "content_digest": result["content_digest"]}


def validate(result, ev=None, approval=None, prior=None, **kwargs):
    options = dict(expected_company_id=TAXPAYER, expected_taxpayer_id=TAXPAYER,
                   expected_tax_year=2024, evidence=evidence() if ev is None else ev,
                   approval=approval, prior_accepted=prior)
    options.update(kwargs)
    return validate_import_proposal(result, **options)


def messages(report):
    return [d.message for d in report["blockers"]]


class ImportProposalValidationTests(unittest.TestCase):
    def test_invalid_top_level_inputs_are_structured_refusals(self):
        with self.assertRaises(DiagnosticError) as ctx:
            validate_import_proposal(None, expected_company_id=TAXPAYER,
                                     expected_taxpayer_id=TAXPAYER, expected_tax_year=2024,
                                     evidence={}, approval=None)
        self.assertEqual(ctx.exception.diagnostic.form, "IMPORT")
        result = proposal()
        with self.assertRaises(DiagnosticError):
            validate_import_proposal(result, expected_company_id=TAXPAYER,
                                     expected_taxpayer_id=TAXPAYER, expected_tax_year=2024,
                                     evidence=[], approval=None)

    def test_fully_evidenced_and_approved_proposal_is_postable_only_as_approval_not_post(self):
        result = proposal()
        report = validate(result, approval=approval_for(result))
        self.assertEqual(report["blockers"], [])
        self.assertTrue(report["postable"])
        self.assertFalse(report["posted"])

    def test_missing_approval_blocks_posting(self):
        result = proposal()
        report = validate(result, approval=None)
        self.assertFalse(report["postable"])
        self.assertFalse(report["posted"])
        self.assertTrue(any("approval" in m.lower() for m in messages(report)))

    def test_approval_for_different_content_blocks_posting(self):
        result = proposal()
        stale = {"approved_by": "reviewer-001", "content_digest": "0" * 64}
        report = validate(result, approval=stale)
        self.assertFalse(report["postable"])
        self.assertTrue(any("approval" in m.lower() for m in messages(report)))

    def test_value_without_evidence_is_blocked(self):
        result = proposal()
        report = validate(result, ev={}, approval=approval_for(result))
        self.assertFalse(report["postable"])
        self.assertTrue(any("evidence" in m.lower() and "split-interest-1" in m for m in messages(report)))

    def test_evidence_needs_document_id_and_page_or_box(self):
        result = proposal()
        no_doc = validate(result, ev={"split-interest-1": {"taxpayer_id": TAXPAYER, "tax_year": 2024, "page": 2}},
                          approval=approval_for(result))
        no_locator = validate(result, ev=evidence(page=None), approval=approval_for(result))
        self.assertFalse(no_doc["postable"])
        self.assertFalse(no_locator["postable"])
        box = validate(result, ev=evidence(page=None, box="B3"), approval=approval_for(result))
        self.assertTrue(box["postable"])

    def test_evidence_from_other_taxpayer_or_year_is_blocked(self):
        result = proposal()
        other_taxpayer = validate(result, ev=evidence(taxpayer_id="synthetic-company-999"),
                                  approval=approval_for(result))
        other_year = validate(result, ev=evidence(tax_year=2023), approval=approval_for(result))
        self.assertFalse(other_taxpayer["postable"])
        self.assertFalse(other_year["postable"])

    def test_taxpayer_or_year_mismatch_with_expected_blocks(self):
        result = proposal()
        report = validate(result, approval=approval_for(result), expected_taxpayer_id="synthetic-company-999")
        self.assertFalse(report["postable"])
        report = validate(result, approval=approval_for(result), expected_tax_year=2023)
        self.assertFalse(report["postable"])

    def test_duplicate_source_for_same_taxpayer_year_is_blocked(self):
        result = proposal()
        prior = {(TAXPAYER, 2024, "doc-bank-2024")}
        report = validate(result, approval=approval_for(result), prior=prior)
        self.assertFalse(report["postable"])
        self.assertTrue(any("duplicate" in m.lower() for m in messages(report)))
        other_year = validate(result, approval=approval_for(result), prior={(TAXPAYER, 2023, "doc-bank-2024")})
        self.assertTrue(other_year["postable"])

    def test_duplicate_proposal_from_prepare_is_blocked(self):
        data = payload()
        first = proposal(data)
        repeated = prepare_import(data, expected_company_id=TAXPAYER, expected_tax_year=2024,
                                  previous_imports={first["import_key"]: first["content_digest"]})
        report = validate(repeated, approval=approval_for(repeated))
        self.assertFalse(report["postable"])

    def test_input_is_not_mutated(self):
        result = proposal()
        before = copy.deepcopy(result)
        validate(result, approval=approval_for(result))
        self.assertEqual(result, before)

    def test_malformed_proposed_input_is_blocked_without_crashing(self):
        result = proposal()
        result["proposed_inputs"] = [None, {"form": "1120-H", "field": "interest",
                                            "source_split_ids": "split-interest-1"}]
        report = validate(result, approval=approval_for(result))
        self.assertFalse(report["postable"])
        self.assertTrue(any("proposed input" in m.lower() for m in messages(report)))

    def test_missing_proposed_inputs_is_blocked(self):
        result = proposal()
        del result["proposed_inputs"]
        report = validate(result, approval=approval_for(result))
        self.assertFalse(report["postable"])
        self.assertTrue(any("proposed input" in m.lower() for m in messages(report)))

    def test_source_split_cannot_back_multiple_proposed_values(self):
        result = proposal()
        result["proposed_inputs"] = [
            {"form": "1120-H", "field": "interest", "source_split_ids": ["split-interest-1"]},
            {"form": "1120-H", "field": "other", "source_split_ids": ["split-interest-1"]},
        ]
        report = validate(result, approval=approval_for(result))
        self.assertFalse(report["postable"])
        self.assertTrue(any("more than one" in m.lower() for m in messages(report)))

    def test_malformed_form_and_field_identifiers_are_structured(self):
        result = proposal()
        result["proposed_inputs"] = [{"form": None, "field": {"bad": True},
                                      "source_split_ids": ["split-interest-1"]}]
        report = validate(result, approval=approval_for(result))
        self.assertFalse(report["postable"])
        self.assertTrue(any("form and field" in m.lower() for m in messages(report)))

    def test_proposal_contract_requires_fields_and_supported_schema(self):
        result = proposal()
        del result["import_key"]
        with self.assertRaises(DiagnosticError):
            validate(result, approval=None)
        result = proposal()
        result["schema_version"] = "aera-taxora/99"
        with self.assertRaises(DiagnosticError):
            validate(result, approval=None)

    def test_duplicate_target_missing_or_invalid_amount_blocked(self):
        result = proposal()
        original = result["proposed_inputs"][0]
        duplicate = dict(original, amount="1.001", source_split_ids=["split-other"])
        result["proposed_inputs"].append(duplicate)
        ev = evidence()
        ev["split-other"] = ev["split-interest-1"]
        report = validate(result, ev=ev, approval=approval_for(result))
        self.assertFalse(report["postable"])
        self.assertTrue(any("same form field" in m for m in messages(report)))
        self.assertTrue(any("exact dollar" in m for m in messages(report)))


if __name__ == "__main__":
    unittest.main()
