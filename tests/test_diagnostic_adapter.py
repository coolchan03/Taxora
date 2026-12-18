import unittest

from taxora.diagnostic_adapter import collect, from_exception
from taxora.diagnostics import DiagnosticError, Target, make, refuse
from taxora.form8839_adoption import adoption_credit
from taxora.form8829_home_office import home_office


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
            lambda: adoption_credit([dict(expenses="1")] * 4, magi="1", reviewed=True),
            lambda: 7,
        ])
        self.assertEqual([d.form for d in found], ["Form 8829", "Form 8839"])
        self.assertEqual(found[0].line, "1")


if __name__ == "__main__":
    unittest.main()
