"""State entry screens: data-driven fields, the TAXORA_STATES switch and unverified labels."""
import os
import unittest
from unittest import mock

from taxora import state_screens

ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": ""})


class StateScreenTests(unittest.TestCase):
    def test_every_form_builds_a_screen_when_states_are_on(self):
        with ON:
            for key in state_screens.FORMS:
                with self.subTest(key=key):
                    self.assertTrue(state_screens.fields(key))

    def test_switch_off_refuses_every_form(self):
        with OFF:
            for key in state_screens.FORMS:
                with self.subTest(key=key):
                    with self.assertRaisesRegex(ValueError, "not active"):
                        state_screens.fields(key)
                    with self.assertRaisesRegex(ValueError, "not active"):
                        state_screens.compute(key, {})

    def test_unverified_states_are_labeled(self):
        for form in state_screens.FORMS.values():
            self.assertEqual(form.label.startswith("UNVERIFIED"), form.code in {"KY", "ME", "MI", "RI", "UT", "VT"})

    def test_compute_runs_the_state_module(self):
        with ON:
            result = state_screens.compute("PA PA-40", {"taxpayer": "1a=50000", "use_tax": "0", "reviewed": "1"})
            rows = dict(state_screens.result_rows(result))
        self.assertEqual(rows["Line 12"], "1535")

    def test_bad_entries_are_refused_in_words(self):
        with ON:
            for values in ({}, {"taxpayer": "oops"}, {"nope": "1"}):
                with self.assertRaises(ValueError):
                    state_screens.compute("PA PA-40", values)

    def test_window_builds_and_calculates(self):
        import tkinter as tk

        from taxora.ui.state_screen import StateScreen
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        try:
            with ON:
                screen = StateScreen(root)
                for key in state_screens.FORMS:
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
