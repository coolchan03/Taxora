"""Required-attachment checks for Form 1120-H (2025). Synthetic amounts only."""
import unittest

from taxora.hoa_attachments import REQUIREMENTS, check

ZERO_LINES = {req.line: "0.00" for req in REQUIREMENTS}


def lines(**changes):
    values = dict(ZERO_LINES)
    values.update(changes)
    return values


class AttachmentTests(unittest.TestCase):
    def test_no_findings_when_nothing_triggers_an_attachment(self):
        self.assertEqual(check(lines(), {}), ())

    def test_nonzero_line_requires_its_form(self):
        findings = check(lines(line5="200.00"), {})
        self.assertEqual([f.form for f in findings], ["Schedule D (Form 1120)"])
        self.assertEqual(findings[0].code, "ATTACHMENT_MISSING")

    def test_attached_form_with_reference_satisfies_the_requirement(self):
        findings = check(lines(line14="75.00"), {"Form 4562": "doc-4562-001"})
        self.assertEqual(findings, ())

    def test_blank_reference_does_not_count_as_attached(self):
        findings = check(lines(line6="10.00"), {"Form 4797": "   "})
        self.assertEqual([f.code for f in findings], ["ATTACHMENT_MISSING"])

    def test_missing_line_is_not_treated_as_zero(self):
        lines_without_14 = dict(ZERO_LINES)
        del lines_without_14["line14"]
        findings = check(lines_without_14, {})
        self.assertIn(("MISSING_INPUT", "line14"), [(f.code, f.line) for f in findings])

    def test_invalid_amount_is_reported(self):
        findings = check(lines(line7="1,000.00"), {})
        self.assertEqual(findings[0].code, "INVALID_INPUT")

    def test_zero_amount_needs_no_attachment(self):
        self.assertEqual(check(lines(line15="0.00"), {}), ())

    def test_citation_appears_in_the_finding(self):
        findings = check(lines(line15="5.00"), {})
        self.assertIn("Line 15", findings[0].message)

    def test_every_requirement_has_a_citation_from_the_instructions(self):
        for req in REQUIREMENTS:
            with self.subTest(line=req.line):
                self.assertTrue(req.citation.startswith("Line "))


if __name__ == "__main__":
    unittest.main()
