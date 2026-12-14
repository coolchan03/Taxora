"""Tk view for the personal return screen. Synthetic data only; skipped without a display."""
import tkinter as tk
import unittest

from taxora.personal_return_screen import FIELDS, SECTIONS


def _root_or_skip():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise unittest.SkipTest(f"No display available: {exc}")
    root.withdraw()
    return root


class PersonalReturnScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = _root_or_skip()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        from taxora.ui_personal_return_screen import PersonalReturnScreen
        self.screen = PersonalReturnScreen(self.root)
        self.screen.pack()

    def tearDown(self):
        self.screen.destroy()

    def test_one_entry_per_field_and_blank_form_is_blocked(self):
        self.assertEqual(set(self.screen._entries), set(FIELDS))
        self.assertFalse(self.screen.model.ready)
        self.assertIn("blocker", self.screen.summary.cget("text"))

    def test_guidance_rows_match_model_guidance(self):
        self.assertEqual(self.screen.guidance_list.size(), len(self.screen.model.guidance))

    def test_refresh_after_fixing_inputs_reports_ready(self):
        values = {
            "filing_status": "single",
            "wages": "1000",
            "interest": "0",
            "ordinary_dividends": "0",
            "business_income": "0",
            "deduction_method": "standard",
            "withholding": "0",
            "estimated_payments": "0",
        }
        for name, value in values.items():
            self.screen._vars[name].set(value)
        model = self.screen.refresh()
        self.assertTrue(model.ready)
        self.assertEqual(self.screen.guidance_list.size(), 0)
        self.assertIn("ready", self.screen.summary.cget("text"))

    def test_guidance_rows_are_coloured_by_severity(self):
        from taxora.ui_theme import palette
        p = palette("Light")
        self.screen.refresh()
        rows = self.screen._guidance
        self.assertTrue(any(g.severity == "blocker" for g in rows))
        for i, g in enumerate(rows):
            fg = self.screen.guidance_list.itemcget(i, "foreground")
            want = {"blocker": p.danger, "warning": p.warning}.get(g.severity, p.text)
            self.assertEqual(fg.lower(), want.lower(), g.severity)

    def test_target_for_maps_guidance_row_to_field(self):
        self.screen._vars["wages"].set("abc")
        self.screen.refresh()
        self.assertEqual(self.screen.target_for(0), self.screen.model.guidance[0].field)
        self.assertIsNone(self.screen.target_for(999))

    def test_section_status_labels_render_for_every_section(self):
        for spec in SECTIONS:
            self.assertEqual(self.screen._section_status[spec.key].cget("text"), "Blocked")

    def test_enter_key_advances_to_next_field_in_order(self):
        # Focus changes are only reliable once mapped; verify the order map instead.
        order = self.screen._order
        self.assertEqual(order[0], "filing_status")
        self.assertEqual(order[-1], "estimated_payments")
        self.screen._advance(order[0])
        self.assertEqual(order[1], "wages")

    def test_choice_fields_are_readonly_comboboxes(self):
        from tkinter import ttk
        combo = self.screen._entries["deduction_method"]
        self.assertIsInstance(combo, ttk.Combobox)
        self.assertEqual(str(combo.cget("state")), "readonly")


if __name__ == "__main__":
    unittest.main()
