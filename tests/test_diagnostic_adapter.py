import unittest

from taxora.diagnostic_adapter import classify_message, collect, extract_location, fix_for, from_exception
from taxora.diagnostics import DiagnosticError, Target, make, refuse
from taxora.form1040x_amended import amend as amend_1040x
from taxora.form8839_adoption import adoption_credit
from taxora.form8829_home_office import home_office
from taxora.schedule_m2 import roll_forward as roll_m2_forward


class AdapterTests(unittest.TestCase):
    def test_form_and_line_are_read_from_the_message(self):
        d = from_exception(ValueError("Form 8829 line 38 cannot exceed line 37."))
        self.assertEqual((d.severity, d.form, d.line), ("blocker", "Form 8829", "38"))
        self.assertEqual(d.target, Target("Form 8829", "38"))

    def test_schedule_with_alphanumeric_line(self):
        d = from_exception(ValueError("Schedule J line 5a is figured from Form 1118; don't enter it too."))
        self.assertEqual((d.form, d.line), ("Schedule J", "5a"))

    def test_message_without_line_still_shown(self):
        d = from_exception(ValueError("Form 8839 input must be reviewed."))
        self.assertEqual((d.form, d.line), ("Form 8839", "n/a"))
        self.assertEqual(d.target, Target("Form 8839", "form"))
        self.assertIn("recalculate", d.fix)

    def test_unknown_form_uses_default_and_empty_message_is_not_dropped(self):
        d = from_exception(ValueError(""), default_form="Form 1040")
        self.assertEqual(d.form, "Form 1040")
        self.assertTrue(d.message)

    def test_existing_diagnostic_is_returned_unchanged(self):
        err = refuse("Form 1120-H", "21", "credit mismatch", "Match line 21 to the credit rows.", Target("hoa", "credits"))
        self.assertIs(from_exception(err), err.diagnostic)

    def test_real_module_refusals_become_diagnostics(self):
        _, found = collect([
            lambda: home_office(area_business="2001", area_total="2000", line8="0", reviewed=True),
            lambda: adoption_credit([dict(expenses="1", foreign=True, status="not_final")], magi="1", reviewed=True),
            lambda: 7,
        ])
        self.assertEqual([d.form for d in found], ["Form 8829", "Form 8839"])
        self.assertEqual(found[0].line, "1")

    def test_classify_message_counts_location(self):
        self.assertEqual(classify_message("Form 8829 line 38 cannot exceed line 37."), "form_line")
        self.assertEqual(classify_message("Form 8839 input must be reviewed."), "form_only")
        self.assertEqual(classify_message("something is wrong"), "none")
        self.assertEqual(classify_message(""), "none")
        self.assertEqual(classify_message(None), "none")

    def test_extract_location_defaults_when_missing(self):
        self.assertEqual(extract_location("Schedule J line 5a is figured from Form 1118."), ("Schedule J", "5a"))
        self.assertEqual(extract_location("Form 8839 input must be reviewed."), ("Form 8839", "n/a"))
        self.assertEqual(extract_location("no form here", default_form="Form 1040"), ("Form 1040", "n/a"))

    def test_fix_is_chosen_from_the_words_in_the_message(self):
        self.assertIn("within the limit", fix_for("Form 8829 line 38 cannot exceed line 37."))
        self.assertIn("so they match", fix_for("Form 1120 line 33 payments do not reconcile to Schedule J line 23."))
        zero_or_more = fix_for("Form 1040-X line 4a can't be negative.")
        self.assertIn("zero or a positive amount", zero_or_more)
        self.assertTrue(zero_or_more.endswith("then recalculate."))
        missing = fix_for("Missing Schedule M-2 input: line 1 beginning balance.")
        self.assertIn("Enter the missing value", missing)
        self.assertIn("Attach the document", fix_for("Form 8283 requires an appraiser attachment."))
        self.assertIn("supported input", fix_for("Form 8801 Part III is required and is not built."))
        self.assertIn("valid option", fix_for("Form 8941 line C must be one of the listed answers."))
        self.assertIn("Review the input", fix_for("Form 8839 input must be reviewed."))
        self.assertIn("recalculate", fix_for("Something unexpected happened."))

    def test_explicit_fix_text_wins(self):
        self.assertEqual(fix_for("Form 8978 line 5 needs a statement. Fix: Enter the reviewed statement amount."),
                         "Enter the reviewed statement amount.")

    def test_converted_module_refusals_carry_form_line_message_and_fix(self):
        err = None
        try:
            roll_m2_forward(None, "0", "0", "0", "0", "0", "0")
        except DiagnosticError as exc:
            err = exc
        self.assertIsNotNone(err)
        d = from_exception(err)
        self.assertEqual((d.form, d.line), ("Schedule M-2", "1"))
        self.assertIn("Missing M-2 input: line 1 beginning balance.", d.message)
        self.assertTrue(d.fix.endswith("."))
        self.assertIn("Enter", d.fix)

    def test_converted_review_refusal_uses_form_level_line(self):
        err = None
        try:
            amend_1040x(original={}, corrected={}, reviewed=False)
        except DiagnosticError as exc:
            err = exc
        self.assertIsNotNone(err)
        d = from_exception(err)
        self.assertEqual((d.form, d.line), ("Form 1040-X", "n/a"))
        self.assertIsNone(d.target)      # the panel resolves the form screen from the form label
        self.assertIn("reviewed", d.fix.lower())
        self.assertIn("recalculate", fix_for(d.message))

if __name__ == "__main__":
    unittest.main()
