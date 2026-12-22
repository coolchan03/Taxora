"""Form 1120-H (2025) entry screen: every HOA line a diagnostic can name resolves to a screen field or refuses cleanly.

Headless only (no Tk). Uses the reviewed map in data/pdf_field_maps/1120h-2025.json through taxora.form_screens.
"""
import unittest

from taxora import form_screens as fs
from taxora.diagnostics import make
from taxora.diagnostics_panel_model import resolve_target
from taxora.form_screens import HOA_FORM, HOA_LINES, hoa_field_name

# Every HOA line text that the HOA modules (taxora/hoa_*.py) put on a diagnostic or refusal.
HOA_DIAGNOSTIC_LINES = ("1", "5", "6", "8", "14", "18", "19", "20", "21", "22", "23", "23d", "23e", "23f", "23g",
                        "23g-25", "24", "25", "26", "26a", "26b", "26c", "26d", "26e")
# Fillable 2025 Form 1120-H lines that must land on a real field (not just the screen).
FILLABLE_HOA_LINES = ("1", "2", "3", "5", "6", "8", "14", "21", "22", "23a", "23d", "23e", "23f", "23g", "24", "25",
                      "26a", "26b", "26c", "26e")


def _field_names():
    return {f.name for section in fs.sections_for(HOA_FORM) for f in section.fields}


class HoaEntryScreenTests(unittest.TestCase):
    def test_hoa_screen_is_available_and_visually_checked(self):
        self.assertIn(HOA_FORM, fs.available_forms())
        self.assertEqual(fs.TITLES[HOA_FORM], "Form 1120-H")

    def test_fillable_lines_resolve_to_existing_screen_fields(self):
        names = _field_names()
        for line in FILLABLE_HOA_LINES:
            with self.subTest(line=line):
                name = hoa_field_name(line)
                self.assertIsNotNone(name)
                self.assertIn(name, names)
                self.assertEqual(fs.resolve_target("Form 1120-H", line), (HOA_FORM, name))

    def test_refund_and_deposit_lines_use_their_printed_widgets(self):
        self.assertEqual(hoa_field_name("26a"), "1120h:p1:w18")   # credited to 2026 estimated tax
        self.assertEqual(hoa_field_name("26c"), "1120h:p1:w19")   # routing number
        self.assertEqual(hoa_field_name("26e"), "1120h:p1:w20")   # account number
        self.assertEqual(hoa_field_name("26d.checking"), "1120h:p1:cb8")
        self.assertEqual(hoa_field_name("26d.savings"), "1120h:p1:cb9")
        self.assertEqual(fs.resolve_target("Form 1120-H", "Line 26c"), (HOA_FORM, "1120h:p1:w19"))

    def test_every_diagnostic_line_resolves_to_a_screen_key(self):
        for line in HOA_DIAGNOSTIC_LINES:
            with self.subTest(line=line):
                self.assertEqual(fs.resolve_target("Form 1120-H", line)[0], HOA_FORM)
                self.assertEqual(fs.screen_key("Form 1120-H"), HOA_FORM)

    def test_diagnostic_lines_without_a_box_open_the_screen_without_a_field(self):
        for line in ("18", "23", "26", "26d"):
            with self.subTest(line=line):
                self.assertIsNone(hoa_field_name(line))
                self.assertEqual(fs.resolve_target("Form 1120-H", line), (HOA_FORM, None))

    def test_unknown_hoa_line_is_refused_cleanly(self):
        for line in ("0", "27", "23h", "26f", "99"):
            with self.subTest(line=line):
                with self.assertRaises(ValueError) as ctx:
                    hoa_field_name(line)
                self.assertIn("Form 1120-H", str(ctx.exception))
        for line in ("", None):   # blank lines are refused by the diagnostic layer
            with self.subTest(line=line), self.assertRaises(ValueError):
                hoa_field_name(line)
        # The screen still opens, but no wrong field is focused.
        self.assertEqual(fs.resolve_target("Form 1120-H", "99"), (HOA_FORM, None))

    def test_panel_model_routes_hoa_diagnostics_to_fields(self):
        d = make("blocker", "Form 1120-H", "26c", "Invalid routing number on line 26c.", "Enter the 9-digit routing number.")
        target = resolve_target(d)
        self.assertEqual((target.screen, target.field), (HOA_FORM, "1120h:p1:w19"))

    def test_hoa_line_set_covers_the_printed_form(self):
        self.assertEqual(len(HOA_LINES), 26 + 7 + 5)
        self.assertTrue({"1", "26", "26e", "23g"} <= HOA_LINES)


if __name__ == "__main__":
    unittest.main()
