"""Tk diagnostics panel: Enter and double-click jump to the input. Skipped without a display.

The module is loaded by file path because taxora/ui.py (module) and taxora/ui/ (package)
share a name; a plain import of taxora.ui.diagnostics_panel would resolve to ui.py.
"""
import importlib.util
import unittest
from pathlib import Path

from taxora.diagnostics import make

_PANEL_PATH = Path(__file__).resolve().parents[1] / "taxora" / "ui" / "diagnostics_panel.py"


def _load_panel_module():
    spec = importlib.util.spec_from_file_location("taxora_ui_diagnostics_panel", _PANEL_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


try:
    import tkinter as tk
except ImportError:  # pragma: no cover
    tk = None


def _make_root():
    if tk is None:
        raise unittest.SkipTest("tkinter is not available")
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise unittest.SkipTest(f"no display: {exc}")
    root.withdraw()
    return root


class DiagnosticsPanelTests(unittest.TestCase):
    def setUp(self):
        self.root = _make_root()
        self.addCleanup(self.root.destroy)
        self.panel_module = _load_panel_module()
        self.calls = []
        items = [
            make("info", "Form 1120-H", "3", "Info note.", "Review."),
            make("blocker", "Form 1120-H", "24", "Balance due unresolved.", "Enter 23g on 23a."),
            make("warning", "Schedule E", "10", "Missing year.", "Enter year."),
        ]
        self.panel = self.panel_module.DiagnosticsPanel(
            self.root, navigate=lambda screen, field: self.calls.append((screen, field))
        )
        self.panel.pack()
        self.panel.set_diagnostics(items)

    def test_rows_are_listed_in_model_sort_order(self):
        self.assertEqual(
            [self.panel.tree.item(iid, "values")[0] for iid in self.panel.tree.get_children()],
            ["blocker", "warning", "info"],
        )

    def test_enter_on_selected_row_navigates_to_target(self):
        first = self.panel.tree.get_children()[0]
        self.panel.tree.selection_set(first)
        self.panel.tree.focus(first)
        # A withdrawn window does not receive key events, so check the binding and call its handler.
        self.assertTrue(self.panel.tree.bind("<Return>"))
        self.panel._on_activate_key(None)
        self.assertEqual(self.calls, [("1120h", "1120h:p1:24")])

    def test_double_click_on_row_navigates_to_target(self):
        second = self.panel.tree.get_children()[1]
        self.panel.activate_row(second)
        self.assertEqual(self.calls, [("1040se", "1040se:p1:10")])

    def test_activation_with_no_selection_does_nothing(self):
        self.panel.tree.selection_remove(self.panel.tree.selection())
        self.panel.activate_selected()
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
