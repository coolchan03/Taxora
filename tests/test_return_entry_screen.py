import unittest

from taxora.return_entry_screen import EntryField, EntrySection, build_entry_screen


SECTIONS = (EntrySection("income", "Income", (
    EntryField("wages", "Wages", "Form 1040", "1a"),
    EntryField("status", "Status", "Form 1040", "1", "choice", choices=("single", "mfj")),
)),)


class ReturnEntryScreenTests(unittest.TestCase):
    def test_verified_specs_build_ready_model(self):
        model = build_entry_screen({"wages": "1200.50", "status": "single"}, tax_year=2025, sections=SECTIONS)
        self.assertTrue(model.ready)
        self.assertEqual(model.sections[0].fields[0].status, "ok")

    def test_missing_and_invalid_values_are_targeted(self):
        model = build_entry_screen({"wages": "abc", "status": "other"}, tax_year=2025, sections=SECTIONS)
        self.assertFalse(model.ready)
        self.assertEqual([d.field for d in model.diagnostics], ["wages", "status"])
        self.assertEqual(model.focus, "wages")

    def test_unverified_or_duplicate_spec_shape_is_refused(self):
        bad = (EntrySection("x", "X", (EntryField("same", "A", "Form", "1"),)),
               EntrySection("y", "Y", (EntryField("same", "B", "Form", "2"),)))
        with self.assertRaises(ValueError):
            build_entry_screen({}, tax_year=2025, sections=bad)


if __name__ == "__main__":
    unittest.main()
