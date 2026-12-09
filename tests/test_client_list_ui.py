"""Tk tests for the client list view (item 14.2). Skipped without a display."""
import tkinter as tk
import unittest

from taxora.client_list import ClientListModel

try:
    _PROBE = tk.Tk()
    _PROBE.withdraw()
    _PROBE.destroy()
    _DISPLAY_ERROR = None
except tk.TclError as error:  # no display available
    _DISPLAY_ERROR = str(error)

RECORDS = [
    {"client_number": "10", "display_name": "Maple Clinic", "client_code": "MAP"},
    {"client_number": "2", "display_name": "Harbor Farms", "client_code": "HAR"},
    {"client_number": "1", "display_name": "Birch Lane", "client_code": "BIR"},
]


@unittest.skipIf(_DISPLAY_ERROR is not None, f"no display: {_DISPLAY_ERROR}")
class ClientListViewTests(unittest.TestCase):
    def setUp(self):
        from taxora.ui.client_list import ClientListView

        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk runtime became unavailable after the module probe: {error}")
        self.addCleanup(self.root.destroy)
        self.view = ClientListView(self.root, ClientListModel(RECORDS))
        self.view.pack()
        self.root.update_idletasks()

    def visible_numbers(self):
        return [self.view.tree.set(iid, "client_number") for iid in self.view.tree.get_children()]

    def test_starts_in_client_number_order(self):
        self.assertEqual(self.visible_numbers(), ["1", "2", "10"])

    def test_header_click_sorts_then_reverses(self):
        self.view.heading_clicked("client_number")
        self.assertEqual(self.visible_numbers(), ["10", "2", "1"])
        self.view.heading_clicked("client_number")
        self.assertEqual(self.visible_numbers(), ["1", "2", "10"])

    def test_keyboard_shortcut_sorts_by_name(self):
        # Synthetic key events need window focus, which a test window may not get,
        # so check the binding exists and run the handler it calls.
        self.assertTrue(self.view.tree.bind("<Control-Key-d>"))
        self.assertEqual(self.view._shortcut_sort("display_name"), "break")
        self.assertEqual(self.view.model.sort_column, "display_name")
        self.assertEqual([self.view.tree.set(i, "display_name") for i in self.view.tree.get_children()],
                         ["Birch Lane", "Harbor Farms", "Maple Clinic"])

    def test_heading_shows_direction_for_active_column(self):
        self.view.heading_clicked("client_number")
        self.assertIn("▼", self.view.tree.heading("client_number", "text"))
        self.assertNotIn("▲", self.view.tree.heading("display_name", "text"))

    def test_sort_state_survives_filtering(self):
        self.view.heading_clicked("client_number")
        self.view.set_filter("e")  # matches Maple Clinic and Birch Lane
        self.assertEqual(self.view.model.sort_column, "client_number")
        self.assertTrue(self.view.model.descending)
        self.assertEqual(self.visible_numbers(), ["10", "1"])

    def test_filter_text_narrows_rows(self):
        self.view.set_filter("harbor")
        self.assertEqual(self.visible_numbers(), ["2"])


if __name__ == "__main__":
    unittest.main()
