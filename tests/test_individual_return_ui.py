"""Entry screen logic for the DRAFT Form 1040 view. Synthetic values only."""
import unittest

from taxora import individual_return_ui as ui


class CollectValuesTests(unittest.TestCase):
    def test_blank_entries_are_omitted_not_zeroed(self):
        self.assertEqual(ui.collect_values({"1a": " 100.00 ", "2b": "", "24": "   "}), {"1a": "100.00"})

    def test_none_entries_are_omitted(self):
        self.assertEqual(ui.collect_values({"1a": None}), {})


class DraftTextTests(unittest.TestCase):
    def test_draft_is_marked_and_prints_entered_lines(self):
        text = ui.draft_text({"1a": "100.00", "24": "", "1z": "100.00"})
        self.assertTrue(text.startswith(ui.BANNER_LINES[0]))
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("Total amount from Form(s) W-2", text)
        self.assertNotIn("Add lines 22 and 23", text)  # line 24 was left blank

    def test_unknown_line_is_refused_with_error(self):
        with self.assertRaises(Exception):
            ui.draft_text({"99": "1.00"})

    def test_bad_amount_is_refused(self):
        with self.assertRaises(ValueError):
            ui.draft_text({"1a": "1.234"})


class ScreenTests(unittest.TestCase):
    def test_screen_shows_draft_when_display_is_available(self):
        import tkinter as tk
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"No display: {exc}")
        root.withdraw()
        try:
            screen = ui.DraftScreen(root)
            screen._vars["1a"].set("100.00")
            text = screen.show()
            self.assertIn("DRAFT - NOT FOR FILING", text)
            self.assertIn("100.00", screen.output.get("1.0", tk.END))
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
