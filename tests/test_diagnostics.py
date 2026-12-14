"""Return diagnostics must name a form line and a fix. Synthetic data only."""
import unittest

from taxora.diagnostics import make


class DiagnosticTests(unittest.TestCase):
    def test_complete_diagnostic_renders_location_and_fix(self):
        d = make("blocker", "Form 1120-H", "24", "Balance due is unresolved.", "Enter line 23g on line 23a.")
        self.assertEqual(
            d.text(),
            "[blocker] Form 1120-H line 24: Balance due is unresolved. Fix: Enter line 23g on line 23a.",
        )

    def test_missing_line_is_refused(self):
        with self.assertRaises(ValueError):
            make("warning", "Form 1120-H", "  ", "x", "y")

    def test_missing_fix_is_refused(self):
        with self.assertRaises(ValueError):
            make("warning", "Form 1120-H", "5", "x", "")

    def test_missing_form_is_refused(self):
        with self.assertRaises(ValueError):
            make("info", "", "5", "x", "y")

    def test_unknown_severity_is_refused(self):
        with self.assertRaises(ValueError):
            make("critical", "Form 1120-H", "5", "x", "y")

    def test_non_string_field_is_refused(self):
        with self.assertRaises(ValueError):
            make("info", "Form 1120-H", 5, "x", "y")


if __name__ == "__main__":
    unittest.main()
