"""Tk construction tests for the HOA screen (item 3.9). Skipped when no display is available."""
import tkinter as tk
import unittest

from taxora.hoa_income_classification import IncomeItem


def _display_available() -> bool:
    try:
        root = tk.Tk()
    except tk.TclError:
        return False
    root.destroy()
    return True


HAS_DISPLAY = _display_available()


class HoaLaunchTests(unittest.TestCase):
    def test_standalone_does_not_require_client_database(self):
        from unittest.mock import patch
        from taxora.__main__ import main
        with patch("taxora.ui.hoa_screen.open_hoa") as launch:
            self.assertEqual(main(["--hoa"]), 0)
            launch.return_value.mainloop.assert_called_once_with()


@unittest.skipUnless(HAS_DISPLAY, "no display available for Tk")
class HoaScreenWidgetTests(unittest.TestCase):
    def setUp(self):
        from taxora.ui.hoa_screen import HoaScreen
        self.root = tk.Tk()
        self.screen = HoaScreen(self.root, mode=None)
        self.screen.pack()
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_toolbar_reopens_same_worksheet_without_global_shortcuts(self):
        from taxora.ui.app import TaxoraApp
        app = TaxoraApp.__new__(TaxoraApp)
        app.root = self.root
        original = self.root.bind_all("<F5>")
        app._open_hoa()
        window = app._hoa_window
        app._open_hoa()
        self.assertIs(window, app._hoa_window)
        self.assertTrue(window.bind("<F5>"))
        window.destroy()
        self.assertEqual(self.root.bind_all("<F5>"), original)

    def test_empty_screen_is_blocked_and_shows_the_missing_items_error(self):
        self.assertEqual(self.screen.status_var.get(), "Blocked: fix errors")
        self.assertEqual(len(self.screen.diag_tree.get_children()), 1)

    def test_adding_a_valid_item_renders_income_and_tests(self):
        self.screen.label_var.set("monthly dues")
        self.screen.category_var.set("Residential assessment")
        self.screen.amount_var.set("900.00")
        self.screen.add_item()
        self.screen.expend_var.set("1000.00")
        self.screen.qualifying_var.set("950.00")
        self.screen._refresh()
        self.assertEqual(len(self.screen.items_tree.get_children()), 1)
        self.assertEqual(self.screen.items_tree.item("0", "values")[2], "Yes")
        self.assertEqual(len(self.screen.tests_tree.get_children()), 2)

    def test_delete_key_path_removes_selected_item(self):
        self.screen.items = [IncomeItem("a", "assessment_residential", "10.00"),
                             IncomeItem("b", "assessment_residential", "20.00")]
        self.screen._refresh()
        self.screen.items_tree.selection_set("1")
        self.screen.remove_selected()
        self.assertEqual([i.label for i in self.screen.items], ["a"])


if __name__ == "__main__":
    unittest.main()
