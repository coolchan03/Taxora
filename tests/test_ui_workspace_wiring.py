"""Wiring smoke test for taxora/ui/workspace.py without Tk.

Tk is replaced by MagicMock modules and the two heavy widgets by small fakes, so this proves the view calls real
Workspace methods with the right arguments (no typos, no missing methods). It cannot show layout or appearance.
"""
import sys
import tempfile
import types
import unittest
from unittest import mock

from taxora.workspace import Workspace


class FakeEntry:
    def __init__(self, master, *, tax_year, sections, values=None, palette=None, on_change=None):
        self.sections, self.vals, self.focused = sections, dict(values or {}), None

    def pack(self, **k):
        pass

    def values(self):
        names = [f.name for s in self.sections for f in s.fields]
        return {n: self.vals.get(n, "") for n in names}

    def focus_field(self, name):
        self.focused = name


class FakeScrolled:
    def __init__(self, master):
        self.inner = mock.MagicMock()

    def pack(self, **k):
        pass


class FakePanel:
    def __init__(self, master, navigate, diagnostics=()):
        self.navigate, self.rows = navigate, []

    def pack(self, **k):
        pass

    def set_diagnostics(self, rows):
        self.rows = list(rows)


def load_view():
    tk = mock.MagicMock(name="tkinter")
    for name in ("tkinter", "tkinter.ttk", "tkinter.filedialog", "tkinter.messagebox"):
        sys.modules[name] = tk if name == "tkinter" else getattr(tk, name.split(".")[1])
    tk.ttk = sys.modules["tkinter.ttk"]
    ent = types.ModuleType("taxora.ui.return_entry_screen")
    ent.ReturnEntryScreen = FakeEntry
    pan = types.ModuleType("taxora.ui.diagnostics_panel")
    pan.DiagnosticsPanel = FakePanel
    theme = types.ModuleType("taxora.ui_theme")
    theme.apply_theme = lambda *a, **k: None
    theme.column_width = lambda _w, width: width
    theme.empty_note = theme.fit_window = theme.use_real_pixels = lambda *a: None
    sys.modules.update({"taxora.ui.return_entry_screen": ent, "taxora.ui.diagnostics_panel": pan, "taxora.ui_theme": theme})
    sys.modules.pop("taxora.ui.workspace", None)
    import importlib
    return importlib.import_module("taxora.ui.workspace"), tk


class WiringTests(unittest.TestCase):
    def setUp(self):
        self.saved = {k: sys.modules.get(k) for k in ("tkinter", "tkinter.ttk", "tkinter.filedialog", "tkinter.messagebox",
                                                      "taxora.ui.return_entry_screen", "taxora.ui.diagnostics_panel", "taxora.ui_theme", "taxora.ui.workspace")}
        self.view, self.tk = load_view()
        self.view._Scrolled = FakeScrolled
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Workspace(self.tmp.name, preparer="AB")
        self.path = self.ws.create_client(number="7", code="T", name="Test", entity="1040")
        self.app = self.view.WorkspaceApp(mock.MagicMock(), self.ws)

    def tearDown(self):
        self.ws.close()
        self.tmp.cleanup()
        for name in ("approvals_screen", "grid_screen", "preview_panel"):      # imported against the fake tkinter
            sys.modules.pop(f"taxora.ui.{name}", None)
            vars(sys.modules["taxora.ui"]).pop(name, None)
        for k, v in self.saved.items():
            parent, _, name = k.rpartition(".")
            if parent in sys.modules and vars(sys.modules[parent]).get(name) is sys.modules.get(k):
                delattr(sys.modules[parent], name)      # "from taxora.ui import x" reads the attribute, not sys.modules
                if v is not None:
                    setattr(sys.modules[parent], name, v)
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v

    def test_every_screen_builds_and_client_opens(self):
        self.assertEqual(set(self.app.frames), set(self.view.SCREENS))
        self.app.client_paths = {"0": self.path}
        self.app.client_tree.selection.return_value = ("0",)
        self.app.open_selected()
        self.assertIsNotNone(self.ws.store)

    def test_form_entry_save_problems_and_jump(self):
        self.ws.open_client(self.path)
        self.app.refresh_forms()
        self.assertIn("1040sc", self.app.form_keys)
        self.app.pick_form("1040sc")
        self.app.entry.vals["1040sc:p1:8"] = "12.345"
        self.app.save()
        self.assertEqual(self.ws.values("1040sc"), {"1040sc:p1:8": "12.345"})
        self.app.refresh_problems()
        row = self.app.panel.rows[0]
        self.app.jump(row.target.screen, row.target.field)
        self.assertEqual((self.app.entry_form, self.app.entry.focused), ("1040sc", "1040sc:p1:8"))
        self.app.entry.vals["1040sc:p1:8"] = "12.34"
        self.app.save()
        self.app.refresh_problems()
        self.assertEqual(self.app.panel.rows, [])

    def open_2026(self, index):
        """Open the 2026 window on one screen; returns the entry widgets made, newest last."""
        made, real = [], FakeEntry

        class Entry(real):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                made.append(self)

            def destroy(self):
                pass
        sys.modules["taxora.ui.return_entry_screen"].ReturnEntryScreen = Entry
        sys.modules["taxora.ui_theme"].palette = mock.MagicMock()
        self.tk.Listbox.return_value.curselection.return_value = (index,)
        self.app.open_2026()
        return made

    def test_2026_entries_are_saved_when_the_client_is_left(self):
        from taxora.screens_2026 import SCREENS
        index = list(SCREENS).index("1040")
        self.ws.open_client(self.path)
        self.open_2026(index)[-1].vals["1040:l1z"] = "500"
        self.assertTrue(self.app._confirm_leave())
        self.assertEqual(self.ws.entries_2026("1040"), {"l1z": "500"})
        self.assertEqual(self.open_2026(index)[-1].vals, {"1040:l1z": "500"})

    def test_2026_window_never_saves_into_another_client(self):
        from taxora.screens_2026 import SCREENS
        other = self.ws.create_client(number="8", code="U", name="Other", entity="1040")
        self.ws.open_client(self.path)
        entry = self.open_2026(list(SCREENS).index("1040"))[-1]
        entry.vals["1040:l1z"] = "500"
        self.ws.open_client(other)
        self.view.messagebox.askokcancel.return_value = False
        self.assertFalse(self.app._confirm_leave())          # refused to save, and the user chose to stay
        self.assertEqual(self.ws.entries_2026("1040"), {})

    def test_2026_entry_needs_an_open_client(self):
        self.app.open_2026()
        self.assertIsNone(self.app._window_2026)

    def test_audit_and_print_refresh_run(self):
        self.ws.open_client(self.path)
        self.app.refresh_audit()
        self.app.refresh_print()
        self.app.apply_settings()

    def test_grid_pane_ratio_is_saved_and_loaded(self):
        import json
        self.app._grid_ratio_changed(0.42)
        data = json.loads(self.app.settings_path.read_text(encoding="utf-8"))
        self.assertEqual(data["grid_pane"], 0.42)
        self.assertEqual(self.app.grid_pane_ratio, 0.42)
        self.app.grid_pane_ratio = None
        self.app._load_settings()
        self.assertEqual(self.app.grid_pane_ratio, 0.42)

    def test_autosave_records_an_autosave_draft_and_clears_dirty(self):
        self.ws.open_client(self.path)
        self.app.refresh_forms()
        self.app.pick_form("1040")
        self.app.entry.vals["1040:p1:1a"] = "50000"
        self.app._entry_changed()
        self.assertTrue(self.ws.dirty)
        self.app._autosave()
        self.assertFalse(self.ws.dirty)
        self.assertEqual(self.ws.values("1040"), {"1040:p1:1a": "50000"})
        self.assertEqual(self.ws.store.audit_entries()[-1]["action"], "autosave_draft")

    def test_version2_copy_button_makes_a_copy_and_keeps_the_client_open(self):
        self.ws.open_client(self.path)
        self.ws.set_value("1040", "1040:p1:1a", "50000")
        self.ws.save()
        dest = str((__import__("pathlib").Path(self.tmp.name) / "copy.taxora").resolve())
        self.view.filedialog.asksaveasfilename.return_value = dest
        self.app.migrate_v2()
        self.assertTrue(__import__("pathlib").Path(dest).is_file())
        self.assertFalse(self.ws.v2)
        self.view.messagebox.showinfo.assert_called()

    def test_hoa_diagnostic_target_jumps_to_the_1120h_screen(self):
        self.ws.open_client(self.path)
        self.app.refresh_forms()
        self.assertIn("1120h", self.app.form_keys)
        self.app.pick_form("1120h")
        self.app.entry.vals["1120h:p1:24"] = "123.45"
        self.app.save()
        self.app.jump("1120h", "1120h:p1:24")
        self.assertEqual((self.app.entry_form, self.app.entry.focused), ("1120h", "1120h:p1:24"))


if __name__ == "__main__":
    unittest.main()
