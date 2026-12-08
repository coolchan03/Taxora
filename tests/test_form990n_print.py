import unittest

from taxora.diagnostics import DiagnosticError
from taxora.form990 import form_990n_eligibility
from taxora.form990n_print import render


class Form990NPrintTests(unittest.TestCase):
    def test_renders_non_fileable_eligibility_summary(self):
        result = form_990n_eligibility(
            tax_year=2025, organization_type="other_exempt_organization",
            gross_receipts="50000")
        text = render(result)
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("ELIGIBLE", text)
        self.assertIn("$50,000.00", text)

    def test_fileable_and_incomplete_results_are_refused(self):
        result = form_990n_eligibility(
            tax_year=2025, organization_type="other_exempt_organization",
            gross_receipts="100")
        with self.assertRaises(DiagnosticError):
            render(result, fileable=True)
        with self.assertRaises(DiagnosticError):
            render({})


if __name__ == "__main__":
    unittest.main()
