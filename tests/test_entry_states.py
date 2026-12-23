"""State entry screens: data-driven fields, the TAXORA_STATES switch and unverified labels."""
import os
import unittest
from unittest import mock

from taxora import entry_states

ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": ""})


class StateScreenTests(unittest.TestCase):
    def test_every_form_builds_a_screen_when_states_are_on(self):
        with ON:
            for key in entry_states.FORMS:
                with self.subTest(key=key):
                    self.assertTrue(entry_states.fields(key))

    def test_switch_off_refuses_every_form(self):
        with OFF:
            for key in entry_states.FORMS:
                with self.subTest(key=key):
                    with self.assertRaisesRegex(ValueError, "not active"):
                        entry_states.fields(key)
                    with self.assertRaisesRegex(ValueError, "not active"):
                        entry_states.compute(key, {})

    def test_unverified_states_are_labeled(self):
        for form in entry_states.FORMS.values():
            self.assertEqual(form.label.startswith("UNVERIFIED"), form.code in {"KY", "ME", "MI", "RI", "UT", "VT"}
                             or form.key in entry_states.UNVERIFIED_FORMS)

    def test_compute_runs_the_state_module(self):
        with ON:
            result = entry_states.compute("PA PA-40", {"taxpayer": "1a=50000", "use_tax": "0", "reviewed": "1"})
            rows = dict(entry_states.result_rows(result))
        self.assertEqual(rows["Line 12"], "1535")

    def test_county_code_is_passed_as_a_number(self):
        with ON:
            values = {"filing_status": "single", "federal_agi": "50000", "county": "49", "reviewed": "1"}
            self.assertTrue(entry_states.compute("IN IT-40", values))

    def test_bad_entries_are_refused_in_words(self):
        with ON:
            for values in ({}, {"taxpayer": "oops"}, {"nope": "1"}):
                with self.assertRaises(ValueError):
                    entry_states.compute("PA PA-40", values)

    def test_window_builds_and_calculates(self):
        import tkinter as tk

        from taxora.ui.entry_states import StateScreen
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        try:
            with ON:
                screen = StateScreen(root)
                for key in entry_states.FORMS:
                    screen.load(key)
                    self.assertEqual(screen.key, key)
                screen.load("PA PA-40")
                screen.vars["taxpayer"].set("1a=50000")
                screen.vars["use_tax"].set("0")
                screen.vars["reviewed"].set("1")
                screen.calculate()
                self.assertTrue(screen.tree.get_children())
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
