"""Converted custom DiagnosticError messages keep a real form, fix and location.

These tests guard the exact-location review in docs/DIAGNOSTIC_EXACT_REVIEW.md:
- no string-raised converted site falls back to the generic ``Return`` form;
- representative errors resolve through the adapter to the class form context,
  message location or class fix without changing ``str(error)``;
- the generated report stays current.
"""
import importlib.util
import sys
import unittest
from pathlib import Path

from taxora.diagnostic_adapter import extract_location, from_exception
from taxora.diagnostics import DiagnosticError, Target
from taxora.amt_6251 import AmtError
from taxora.practice import PracticeCase
from taxora.schedule_c import ScheduleCError
from taxora.state_la_credits import LouisianaCreditInputError

ROOT = Path(__file__).resolve().parent.parent


def _load_review_module():
    spec = importlib.util.spec_from_file_location(
        "review_generic_diagnostics", ROOT / "scripts" / "review_generic_diagnostics.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


review = _load_review_module()


class AuditRatchetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = review.analyze(ROOT)
        cls.totals = cls.result["totals"]

    def test_no_string_raised_site_falls_back_to_generic_return(self):
        self.assertEqual(self.totals.get("generic_return", 0), 0)
        self.assertEqual([site for site in self.result["sites"] if site["kind"] == "generic_return"], [])

    def test_class_form_and_fix_defaults_cover_converted_classes(self):
        self.assertGreaterEqual(self.totals.get("classes_with_default_form", 0), 90)
        self.assertGreaterEqual(self.totals.get("classes_with_default_fix", 0), 90)
        self.assertGreater(self.totals.get("class_default_form", 0), 600)
        self.assertEqual(self.totals.get("fix_inferred", 0), 0)

    def test_class_default_sites_are_listed_in_the_report(self):
        listed = [site for site in self.result["sites"] if site["kind"] == "class_default_form"]
        self.assertEqual(len(listed), self.totals.get("class_default_form", 0))
        for site in listed:
            self.assertNotEqual(site["form"], "Return", site)
            self.assertTrue(site["form"])

    def test_explicit_generic_refuse_does_not_grow(self):
        self.assertLessEqual(self.totals.get("explicit_generic_refuse", 0), 1)

    def test_generated_report_is_current(self):
        text = review.OUTPUT.read_text(encoding="utf-8")
        self.assertEqual(text, review.render_report(self.result),
                         "docs/DIAGNOSTIC_EXACT_REVIEW.md is stale; run: python scripts/review_generic_diagnostics.py")


class RepresentativeDiagnosticTests(unittest.TestCase):
    def test_practice_case_error_gets_practice_form_and_explicit_fix(self):
        with self.assertRaises(DiagnosticError) as caught:
            PracticeCase(client_id="", tax_year=2025, form="1040")
        err = caught.exception
        self.assertEqual(str(err), "Client id must be a non-empty text value.")
        d = from_exception(err)
        self.assertEqual((d.form, d.line), ("Practice", "n/a"))
        self.assertEqual(d.target, Target("Practice", "form"))
        self.assertEqual(d.fix, "Correct the practice record value named in the message, then retry.")
        self.assertIn("non-empty text value", d.message)

    def test_amt_error_names_form_6251_when_message_does_not_start_with_it(self):
        err = AmtError("Only 2024, 2025 and 2026 Form 6251 are built.")
        self.assertEqual(str(err), "Only 2024, 2025 and 2026 Form 6251 are built.")
        d = from_exception(err)
        self.assertEqual(d.form, "Form 6251")
        self.assertEqual(d.line, "n/a")
        self.assertEqual(d.fix, "Use a supported tax year, filing status or Form 6251 amount named in the "
                                "message, then recalculate.")
        self.assertEqual(AmtError.default_form, "Form 6251")

    def test_schedule_c_error_uses_schedule_context_and_target(self):
        err = ScheduleCError("Fees cannot be negative.")
        d = from_exception(err)
        self.assertEqual((d.form, d.line), ("Schedule C (Form 1040)", "n/a"))
        self.assertEqual(d.target, Target("Schedule C (Form 1040)", "form"))
        self.assertEqual(d.fix, "Correct the Schedule C amount or line named in the message, then recalculate.")

    def test_message_form_and_line_win_over_class_default(self):
        err = ScheduleCError("Form 1120 line 7 is wrong.")
        d = from_exception(err)
        self.assertEqual((d.form, d.line), ("Form 1120", "7"))
        self.assertEqual(d.target, Target("Form 1120", "7"))

    def test_explicit_fix_in_message_wins_over_class_default_fix(self):
        text = "Fees cannot be negative. Fix: Enter zero on Schedule C line 30."
        err = ScheduleCError(text)
        self.assertEqual(str(err), text)
        d = from_exception(err)
        self.assertEqual(d.fix, "Enter zero on Schedule C line 30.")
        # The message itself names Schedule C line 30, so the message location wins.
        self.assertEqual((d.form, d.line), ("Schedule C", "30"))

    def test_own_form_line_in_message_supplies_the_printed_line(self):
        err = LouisianaCreditInputError("Louisiana IT-540 line 4 must be reviewed.")
        d = from_exception(err)
        self.assertEqual((d.form, d.line), ("Louisiana IT-540", "4"))
        self.assertEqual(d.target, Target("Louisiana IT-540", "4"))
        self.assertEqual(d.fix, "Enter the reviewed Louisiana IT-540 credit amount or evidence named in the "
                                "message, then recalculate.")
        self.assertEqual(str(err), "Louisiana IT-540 line 4 must be reviewed.")

    def test_default_form_line_extraction_does_not_invent_a_line(self):
        self.assertEqual(extract_location("Louisiana IT-540 line 12 cannot exceed line 11.",
                                          default_form="Louisiana IT-540"), ("Louisiana IT-540", "12"))
        self.assertEqual(extract_location("Fees cannot be negative.", default_form="Schedule C (Form 1040)"),
                         ("Schedule C (Form 1040)", "n/a"))
        # The message's own Form/Schedule still controls the location.
        self.assertEqual(extract_location("Form 1120 line 7 is wrong.", default_form="Schedule C (Form 1040)"),
                         ("Form 1120", "7"))

    def test_diagnostic_is_carried_and_str_keeps_raw_message(self):
        from taxora.practice import PracticeError
        raw = "Save a PracticeManager."
        e = PracticeError(raw)
        self.assertEqual(str(e), raw)
        self.assertEqual(e.diagnostic.form, "Practice")
        self.assertEqual(e.diagnostic.fix, "Correct the practice record value named in the message, then retry.")
        self.assertIs(from_exception(e), e.diagnostic)


if __name__ == "__main__":
    unittest.main()
