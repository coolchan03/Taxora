import contextlib
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from taxora.__main__ import main
from taxora.individual_payroll import digest
from taxora.state_la_credits import IT540_CREDIT_SOURCES

LA_REF = Path(os.environ.get(
    "TAXORA_LA_2025_REFERENCES",
    r"D:\AI Projects\Taxora\references\state-local\US-LA\2025",
))


class LouisianaCreditCliTests(unittest.TestCase):
    def test_louisiana_2025_sources_match_cited_hashes(self):
        if not LA_REF.exists():
            self.skipTest("official Louisiana 2025 reference folder is not mounted")
        for source in IT540_CREDIT_SOURCES:
            with self.subTest(source=source["name"]):
                self.assertEqual(hashlib.sha256((LA_REF / source["name"]).read_bytes()).hexdigest(),
                                 source["sha256"])

    def invoke(self, payload, *, valid_digest=True):
        payload.setdefault("source_revision_id", "synthetic-la-return-r1")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                args = ["--la-credits", str(path)]
                if valid_digest:
                    args += ["--review-digest", digest(payload)]
                code = main(args)
            return code, json.loads(output.getvalue()) if output.getvalue() else None

    def test_eic_mode_returns_pinned_nonfileable_workpaper(self):
        code, result = self.invoke({"tax_year": 2025, "mode": "earned_income_credit",
                                    "inputs": {"federal_eic": "100.00", "federal_eic_received": True}})
        self.assertEqual(code, 0)
        self.assertEqual(result["schedule_f_line_8"], "5")
        self.assertFalse(result["can_file"])
        self.assertEqual(len(result["source_hashes"]), 2)

    def test_refundable_childcare_workpaper_returns_hand_case_and_source_pins(self):
        code, result = self.invoke({"tax_year": 2025,
            "mode": "refundable_childcare_school_readiness",
            "inputs": {"federal_agi": 15000, "joint_return": False,
                "taxpayer_earned_income": "20000", "spouse_earned_income": "0",
                "expenses_by_dependent": ["4000"],
                "qualified_star_counts": {"2": 0, "3": 0, "4": 0, "5": 1},
                "eligibility_reviewed": True, "star_evidence_reviewed": True}})
        self.assertEqual(code, 0)
        self.assertEqual(result["worksheet"]["line11_refundable_childcare_credit"], "525.00")
        self.assertEqual(result["worksheet"]["line15_refundable_school_readiness_credit"], "1050")
        self.assertFalse(result["can_file"])
        self.assertEqual(result["sources"][0]["sha256"], "4a500da8ec82f6cad99a059d7cf25eccafb82962a53499f260baf29238ad8627")

    def test_schedule_e_cli_is_review_digest_bound(self):
        code, result = self.invoke({"tax_year": 2025, "mode": "schedule_e",
            "inputs": {"federal_agi": "100000",
                "addbacks": {"2A": "0", "2B": "0", "2C": "0", "2D": "0", "2E": "0"},
                "exempt_income": [], "source_eligibility_reviewed": True}})
        self.assertEqual(code, 0)
        self.assertEqual(result["schedule_e"]["form_it540_line7"], "100000.00")
        self.assertFalse(result["can_file"])

    def test_school_expense_deductions_cli_returns_schedule_e_codes(self):
        code, result = self.invoke({"tax_year": 2025, "mode": "school_expense_deductions",
            "inputs": {"dependents": [{"category": "home_school",
                "qualified_expenses": "1000", "eligibility_reviewed": True,
                "start_funds_excluded_reviewed": True}]}})
        self.assertEqual(code, 0)
        self.assertEqual(result["school_expense_worksheet"]["schedule_e_18e_home_school"], "500.00")
        self.assertFalse(result["can_file"])

    def test_schedule_c_credit_cli_calculates_playground_credit(self):
        code, result = self.invoke({"tax_year": 2025,
            "mode": "schedule_c_additional_credits",
            "inputs": {"credits": [{"code": "150", "base_amount": "2000",
                                      "eligibility_reviewed": True}]}})
        self.assertEqual(code, 0)
        self.assertEqual(result["additional_priority1_credit_total"], "720.00")
        self.assertFalse(result["can_file"])

    def test_stillborn_child_credit_cli_requires_digest_and_returns_pinned_fixed_amount(self):
        code, result = self.invoke({"tax_year": 2025, "mode": "stillborn_child_credit",
            "inputs": {"stillbirth_in_2025": True, "claimant_is_named_mother": True,
                       "fetal_death_certificate_reviewed": True}})
        self.assertEqual(code, 0)
        self.assertEqual(result["schedule_f_credit"]["amount"], "2000.00")
        self.assertFalse(result["can_file"])

    def test_other_state_credit_cli_returns_reviewed_schedule_c_amount(self):
        code, result = self.invoke({"tax_year": 2025, "mode": "other_state_tax_credit",
            "inputs": {"louisiana_tax_liability": "2000", "total_louisiana_taxable_income": "100000",
                "claims": [{"state": "TX", "net_tax_paid": "1000", "la_income_attributable": "25000",
                    "tax_paid_reviewed": True, "qualifying_state_reviewed": True,
                    "withholding_excluded_reviewed": True,
                    "other_state_return_filed_reviewed": True,
                    "source_records_reviewed": True}]}})
        self.assertEqual(code, 0)
        self.assertEqual(result["schedule_c_line1b_candidate"], "500.00")
        self.assertFalse(result["can_file"])

    def test_digest_required_tamper_refused_and_revision_id_required(self):
        payload = {"tax_year": 2025, "mode": "earned_income_credit",
                   "inputs": {"federal_eic": "100", "federal_eic_received": True}}
        self.assertEqual(self.invoke(payload, valid_digest=False)[0], 1)
        self.assertEqual(self.invoke({**payload, "unexpected": True})[0], 1)

    def test_wrong_year_and_unknown_fields_refused(self):
        code, _ = self.invoke({"tax_year": 2024, "mode": "earned_income_credit",
                               "inputs": {"federal_eic": "100", "federal_eic_received": True}})
        self.assertEqual(code, 1)
        code, _ = self.invoke({"tax_year": 2025, "mode": "earned_income_credit", "extra": 1,
                               "inputs": {"federal_eic": "100", "federal_eic_received": True}})
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
