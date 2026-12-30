"""Audit BUG-019: every entry screen states plainly what it does and never claims to be filing-ready."""
import unittest

from taxora import form_calcs, form_screens, form_capabilities as caps


class CapabilityTests(unittest.TestCase):
    def test_every_entry_screen_has_a_known_capability(self):
        mapping = caps.all_capabilities()
        self.assertEqual(set(mapping), set(form_screens.available_forms()))
        for form, item in mapping.items():
            self.assertIn(item["level"], caps.LEVELS, form)
            self.assertFalse(item["filing_ready"], form)
            self.assertTrue(item["label"], form)
            self.assertTrue(item["tag"], form)

    def test_forms_with_a_calculate_button_say_standalone(self):
        for form in form_calcs.CALCS:
            item = caps.capability(form)
            self.assertEqual(item["level"], "calculates_standalone", form)
            self.assertTrue(item["calculates"], form)
            self.assertIn("form only", item["label"])

    def test_print_only_screens_say_they_do_not_calculate(self):
        others = [f for f in form_screens.available_forms() if f not in form_calcs.CALCS]
        self.assertGreater(len(others), 0)
        self.assertGreater(len(form_screens.available_forms()), 150)
        for form in others:
            item = caps.capability(form)
            self.assertEqual(item["level"], "enters_and_prints", form)
            self.assertFalse(item["calculates"], form)
            self.assertIn("does not calculate", item["label"])

    def test_no_screen_is_labeled_flows_or_validated(self):
        for item in caps.all_capabilities().values():
            self.assertNotIn(item["level"], ("flows_into_return", "validated"))

    def test_unknown_or_missing_form_is_not_called_calculated(self):
        item = caps.capability("no-such-form")
        self.assertEqual(item["level"], "unknown")
        self.assertFalse(item["calculates"])
        self.assertFalse(item["filing_ready"])


if __name__ == "__main__":
    unittest.main()
