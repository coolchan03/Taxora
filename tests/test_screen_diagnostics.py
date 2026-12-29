"""Audit BUG-010: entry-screen, calculate-button and grid refusals carry form, line, reason and fix."""
import unittest

from taxora import entry_grids, form_calcs, form_screens
from taxora.diagnostics import DiagnosticError


class ScreenDiagnosticTests(unittest.TestCase):
    def assertDiagnostic(self, call, form, line, words):
        with self.assertRaises(DiagnosticError) as caught:
            call()
        d = caught.exception.diagnostic
        self.assertEqual(d.severity, "blocker")
        self.assertEqual(d.form, form)
        self.assertEqual(d.line, line)
        self.assertIn(words, d.message)
        self.assertTrue(d.fix.strip())
        self.assertIn("Fix:", str(caught.exception))
        return d

    def test_print_values_refusals_name_the_form_and_line(self):
        self.assertDiagnostic(lambda: form_screens.print_values("1040", {"1040:p1:1a": "abc"}),
                              "Form 1040", "1a", "is not an amount")
        self.assertDiagnostic(lambda: form_screens.print_values("1040", {"1040:p1:1a": "1.005"}),
                              "Form 1040", "1a", "more than two decimals")
        check = next(f.name for s in form_screens.sections_for("1040") for f in s.fields if f.kind == "choice")
        self.assertDiagnostic(lambda: form_screens.print_values("1040", {check: "yes"}),
                              "Form 1040", check.split(":")[-1], "takes X or nothing")
        text_form = text_field = None
        for key in form_screens.available_forms():
            text_field = next((f.name for s in form_screens.sections_for(key) for f in s.fields if f.kind == "text"), None)
            if text_field:
                text_form = key
                break
        self.assertIsNotNone(text_field)
        self.assertDiagnostic(lambda: form_screens.print_values(text_form, {text_field: "x" * 121}),
                              form_screens.TITLES[text_form], text_field.split(":")[-1], "120 characters")
        self.assertDiagnostic(lambda: form_screens.print_values("1040", {"bad": "1"}),
                              "Form 1040", "bad", "does not belong")

    def test_section_g_page_is_refused_as_a_structured_diagnostic(self):
        self.assertDiagnostic(lambda: form_screens.print_values("6765", {"6765:p3:49a": "100"}),
                              "Form 6765", "49a", "Section G")

    def test_screen_lookup_refusals_are_structured(self):
        self.assertDiagnostic(lambda: form_screens.sections_for("notaform"), "notaform", "Entry screen", "Unknown form")
        self.assertDiagnostic(lambda: form_screens._map("nofile"), "nofile", "Field map", "No field map")

    def test_calculate_refusals_are_structured(self):
        self.assertDiagnostic(lambda: form_calcs.run("4952", {}, {}, reviewed=False),
                              "Form 4952", "Review", "Review the entries")
        self.assertDiagnostic(lambda: form_calcs.run("1040", {}, {}, reviewed=True),
                              "Form 1040", "Calculate", "no connected calculation")

    def test_grid_refusals_are_structured(self):
        self.assertDiagnostic(lambda: entry_grids.clean_rows("w2", [{}] * (entry_grids.MAX_ROWS + 1)),
                              entry_grids.GRIDS["w2"].title, "Rows", "rows")
        self.assertDiagnostic(lambda: entry_grids.clean_rows("w2", [{"nope": "1"}]),
                              entry_grids.GRIDS["w2"].title, "Columns", "unknown field")
        typed = [p for p in entry_grids.GRIDS["w2"].columns
                 if not isinstance(p, entry_grids.Repeat) and p.kind != "computed"]
        self.assertDiagnostic(lambda: entry_grids.parse_paste("w2", "\t".join(["x"] * (len(typed) + 2)) + "\n"),
                              entry_grids.GRIDS["w2"].title, "Paste", "more cells")
        rows = "\n".join(["x"] * (entry_grids.MAX_ROWS + 1)) + "\n"
        self.assertDiagnostic(lambda: entry_grids.parse_paste("w2", rows),
                              entry_grids.GRIDS["w2"].title, "Paste", "rows can be pasted")

    def test_number_error_is_a_structured_grid_diagnostic(self):
        with self.assertRaises(ValueError) as caught:
            entry_grids.number("abc")
        self.assertIsInstance(caught.exception, DiagnosticError)
        self.assertEqual(caught.exception.diagnostic.form, "Entry grid")
        self.assertEqual(caught.exception.diagnostic.line, "Amount")


if __name__ == "__main__":
    unittest.main()
