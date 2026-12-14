"""Headless tests for the single context-sensitive navigation model."""
import unittest

from taxora.ui_kit import navigation as nav


def screens():
    return [
        nav.Screen("clients", "Clients", "ctrl+1", contexts=frozenset({"any"})),
        nav.Screen("client", "Client", "ctrl+2", contexts=frozenset({"client"})),
        nav.Screen("return", "Return", "ctrl+3", contexts=frozenset({"client"})),
        nav.Screen("print", "Print preview", "ctrl+p", contexts=frozenset({"return"})),
        nav.Screen("settings", "Settings", "ctrl+,", contexts=frozenset({"any"})),
    ]


class NavigationModelTests(unittest.TestCase):
    def setUp(self):
        self.model = nav.NavigationModel(screens(), start="clients")

    def test_starts_on_requested_screen_with_empty_history(self):
        self.assertEqual(self.model.current, "clients")
        self.assertFalse(self.model.can_go_back())
        self.assertFalse(self.model.can_go_forward())

    def test_unknown_start_screen_is_rejected(self):
        with self.assertRaises(ValueError):
            nav.NavigationModel(screens(), start="missing")

    def test_duplicate_keys_and_shortcuts_are_rejected(self):
        with self.assertRaises(ValueError):
            nav.NavigationModel(screens() + [nav.Screen("clients", "X", "ctrl+9")], start="clients")
        with self.assertRaises(ValueError):
            nav.NavigationModel(screens() + [nav.Screen("x", "X", "Ctrl+1")], start="clients")

    def test_context_filters_visible_screens(self):
        self.assertEqual([s.key for s in self.model.visible_screens()], ["clients", "settings"])
        self.model.set_context("client")
        self.assertEqual([s.key for s in self.model.visible_screens()],
                         ["clients", "client", "return", "settings"])

    def test_navigate_records_history_and_clears_forward(self):
        self.model.set_context("client")
        self.assertTrue(self.model.navigate("client"))
        self.assertTrue(self.model.navigate("return"))
        self.assertEqual(self.model.current, "return")
        self.assertTrue(self.model.back())
        self.assertEqual(self.model.current, "client")
        self.assertTrue(self.model.navigate("settings"))
        self.assertEqual(self.model.current, "settings")
        self.assertFalse(self.model.can_go_forward())

    def test_back_and_forward_round_trip(self):
        self.model.set_context("client")
        self.model.navigate("client")
        self.model.navigate("return")
        self.assertTrue(self.model.back())
        self.assertTrue(self.model.back())
        self.assertEqual(self.model.current, "clients")
        self.assertFalse(self.model.back())
        self.assertTrue(self.model.forward())
        self.assertEqual(self.model.current, "client")
        self.assertTrue(self.model.forward())
        self.assertEqual(self.model.current, "return")
        self.assertFalse(self.model.forward())

    def test_navigating_to_current_screen_is_a_no_op(self):
        self.assertFalse(self.model.navigate("clients"))
        self.assertFalse(self.model.can_go_back())

    def test_hidden_screen_cannot_be_navigated_to(self):
        self.assertFalse(self.model.navigate("print"))
        self.assertEqual(self.model.current, "clients")

    def test_context_change_skips_unavailable_history_entries(self):
        self.model.set_context("client")
        self.model.navigate("client")
        self.model.navigate("return")
        self.model.set_context("any")  # 'client' and 'return' now hidden from history
        self.assertTrue(self.model.back())
        self.assertEqual(self.model.current, "clients")

    def test_keyboard_shortcut_navigates_and_reports_handled(self):
        self.model.set_context("client")
        self.assertTrue(self.model.handle_shortcut("Ctrl+2"))
        self.assertEqual(self.model.current, "client")
        self.assertFalse(self.model.handle_shortcut("ctrl+p"))  # not in client context
        self.assertFalse(self.model.handle_shortcut("ctrl+z"))

    def test_shortcut_normalisation_ignores_case_and_order(self):
        self.model.set_context("client")
        self.model.navigate("client")
        self.assertTrue(self.model.handle_shortcut("1+CTRL"))
        self.assertEqual(self.model.current, "clients")

    def test_back_and_forward_shortcuts(self):
        self.model.set_context("client")
        self.model.handle_shortcut("ctrl+2")
        self.assertTrue(self.model.handle_shortcut("alt+left"))
        self.assertEqual(self.model.current, "clients")
        self.assertTrue(self.model.handle_shortcut("alt+right"))
        self.assertEqual(self.model.current, "client")

    def test_shortcut_map_reflects_context(self):
        self.assertEqual(self.model.shortcut_map(), {"ctrl+1": "clients", "ctrl+,": "settings"})

    def test_unknown_context_is_rejected(self):
        with self.assertRaises(ValueError):
            self.model.set_context("")


if __name__ == "__main__":
    unittest.main()
