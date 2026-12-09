import unittest

from taxora.diagnostics import DiagnosticError
from taxora.form4562_amortization import compute, review_record


class Form4562AmortizationTests(unittest.TestCase):
    def test_computes_new_prior_year_and_midyear_schedules(self):
        result = compute(tax_year=2025, amortizations=[
            {"description": "Synthetic acquired goodwill", "code_section": "197",
             "amortizable_basis": "18000.00", "start_date": "2025-04",
             "amortization_months": 180, "basis_and_treatment_reviewed": True,
             "disposed": False},
            {"description": "Synthetic startup costs", "code_section": "195",
             "amortizable_basis": "18000.00", "start_date": "2024-07",
             "amortization_months": 180, "basis_and_treatment_reviewed": True,
             "disposed": False},
            {"description": "Synthetic foreign research", "code_section": "174-foreign",
             "amortizable_basis": "18000.00", "start_date": "2025-07",
             "amortization_months": 180, "basis_and_treatment_reviewed": True,
             "disposed": False},
        ])
        self.assertEqual(result["line42"], "1500.00")
        self.assertEqual(result["line43"], "1200.00")
        self.assertEqual(result["line44"], "2700.00")
        self.assertEqual(len(result["new_costs"]), 2)
        self.assertEqual(len(result["prior_costs"]), 1)

    def test_computes_section_709_organizational_costs(self):
        row = {"description": "Synthetic organizational costs", "code_section": "709",
               "amortizable_basis": "18000.00", "start_date": "2025-01",
               "amortization_months": 180, "basis_and_treatment_reviewed": True,
               "disposed": False}
        self.assertEqual(compute(tax_year=2025, amortizations=[row])["line42"], "1200.00")

    def test_computes_lease_term_partial_year(self):
        row = {"description": "Synthetic lease acquisition", "code_section": "178",
               "amortizable_basis": "3600.00", "start_date": "2025-10",
               "amortization_months": 36, "basis_and_treatment_reviewed": True,
               "disposed": False}
        self.assertEqual(compute(tax_year=2025, amortizations=[row])["line42"], "300.00")

    def test_domestic_research_election_accepts_reviewed_period_of_60_months_or_more(self):
        row = {"description": "Synthetic domestic research", "code_section": "174A-domestic",
               "amortizable_basis": "8400.00", "start_date": "2025-01",
               "amortization_months": 84, "basis_and_treatment_reviewed": True,
               "disposed": False}
        self.assertEqual(compute(tax_year=2025, amortizations=[row])["line42"], "1200.00")
        row["start_date"] = "2024-01"
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, amortizations=[row])

    def test_section_59e_research_amortization_routes_to_line_43(self):
        row = {"description": "Synthetic section 59(e) research costs",
               "code_section": "59e-174A", "amortizable_basis": "18000.00",
               "start_date": "2025-01", "amortization_months": 120,
               "basis_and_treatment_reviewed": True, "disposed": False}
        result = compute(tax_year=2025, amortizations=[row])
        self.assertEqual(result["line42"], "0.00")
        self.assertEqual(result["line43"], "1800.00")

    def test_review_record(self):
        record = {"tax_year": 2025, "amortizations": [{
            "description": "Synthetic section 197 property", "code_section": "197",
            "amortizable_basis": "18000.00", "start_date": "2025-01",
            "amortization_months": 180, "basis_and_treatment_reviewed": True,
            "disposed": False,
        }]}
        self.assertEqual(review_record(record)["line42"], "1200.00")

    def test_rejects_wrong_period_or_review_flags(self):
        row = {"description": "Synthetic section 197 property", "code_section": "197",
               "amortizable_basis": "18000.00", "start_date": "2025-01",
               "amortization_months": 120, "basis_and_treatment_reviewed": True,
               "disposed": False}
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, amortizations=[row])
        bad_review = dict(row, amortization_months=180, basis_and_treatment_reviewed=False)
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, amortizations=[bad_review])

    def test_rejects_disposition_and_unsupported_code_section(self):
        row = {"description": "Synthetic section 197 property", "code_section": "197",
               "amortizable_basis": "18000.00", "start_date": "2024-01",
               "amortization_months": 180, "basis_and_treatment_reviewed": True,
               "disposed": True}
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, amortizations=[row])
        unsupported = dict(row, disposed=False, code_section="999")
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, amortizations=[unsupported])

    def test_rejects_invalid_year_and_record_schema(self):
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2024, amortizations=[])
        with self.assertRaises(DiagnosticError):
            review_record({"tax_year": 2025, "amortizations": [], "extra": True})


if __name__ == "__main__":
    unittest.main()
