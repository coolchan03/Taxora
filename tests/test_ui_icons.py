"""Save/autosave icon specs and the workspace icon state wiring."""
import importlib
import sys
import tempfile
import types
import unittest
from unittest import mock

from taxora.ui import icons
from taxora.workspace import Workspace

try:
    import tkinter as tk
    _root = tk.Tk()
    _root.destroy()
    HAVE_TK = True
except Exception:  # no tkinter or no display
    HAVE_TK = False


class IconSpecTests(unittest.TestCase):
    def test_every_icon_has_operations_inside_the_unit_square(self):
        self.assertEqual(set(icons.ICON_NAMES), {"save", "unsaved", "saving", "saved", "autosaved"})
        for name in icons.ICON_NAMES:
            spec = icons.icon_spec(name)
            self.assertTrue(spec, name)
            for op in spec:
                kind = op[0]
                self.assertIn(kind, {"rect", "frect", "oval", "foval", "arc", "poly"}, name)
                self.assertTrue(kind.isascii())
                if kind == "poly":
                    for x, y in op[1]:
                        self.assertTrue(0.0 <= x <= 1.0 and 0.0 <= y <= 1.0, name)
                else:
                    coords = op[1:5] if kind == "arc" else op[1:]
                    for value in coords:
                        self.assertTrue(0.0 <= value <= 1.0, name)
                    if kind == "arc":
                        self.assertEqual(len(op), 7, name)
                        self.assertTrue(-360.0 <= op[5] <= 360.0 and -360.0 <= op[6] <= 360.0, name)

    def test_icons_differ_by_state_and_use_no_emoji(self):
        specs = {name: icons.icon_spec(name) for name in icons.ICON_NAMES}
        self.assertEqual(len({tuple(s) for s in specs.values()}), len(specs))
        for name, spec in specs.items():
            text = repr(spec)
            self.assertTrue(all(ord(ch) < 128 for ch in text), name)

    def test_unknown_icon_is_refused(self):
        with self.assertRaises(ValueError):
            icons.icon_spec("printer")

    def test_save_icon_state_transitions(self):
        self.assertEqual(icons.save_icon_state(), "save")
        self.assertEqual(icons.save_icon_state(dirty=True), "unsaved")
        self.assertEqual(icons.save_icon_state(dirty=True, pending=True), "saving")
        self.assertEqual(icons.save_icon_state(last="saved"), "saved")
        self.assertEqual(icons.save_icon_state(last="autosaved"), "autosaved")
        self.assertEqual(icons.save_icon_state(dirty=True, last="saved"), "unsaved")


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


def _load_view():
    tkmod = mock.MagicMock(name="tkinter")
    for name in ("tkinter", "tkinter.ttk", "tkinter.filedialog", "tkinter.messagebox"):
        sys.modules[name] = tkmod if name == "tkinter" else getattr(tkmod, name.split(".")[1])
    tkmod.ttk = sys.modules["tkinter.ttk"]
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
    return importlib.import_module("taxora.ui.workspace")


class WorkspaceIconWiringTests(unittest.TestCase):
    """Uses the same mocked Tk harness as tests/test_ui_workspace_wiring.py (no display needed)."""

    def setUp(self):
        keys = ("tkinter", "tkinter.ttk", "tkinter.filedialog", "tkinter.messagebox",
                "taxora.ui.return_entry_screen", "taxora.ui.diagnostics_panel", "taxora.ui_theme",
                "taxora.ui.workspace")
        self.saved = {k: sys.modules.get(k) for k in keys}
        self.view = _load_view()
        self.view._Scrolled = FakeScrolled
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Workspace(self.tmp.name, preparer="AB")
        self.path = self.ws.create_client(number="8", code="ICO", name="Icon Test", entity="1040")
        self.app = self.view.WorkspaceApp(mock.MagicMock(), self.ws)

    def tearDown(self):
        self.ws.close()
        self.tmp.cleanup()
        for name in ("approvals_screen", "grid_screen", "preview_panel"):      # imported against the fake tkinter
            sys.modules.pop(f"taxora.ui.{name}", None)
            vars(sys.modules["taxora.ui"]).pop(name, None)
        for key, value in self.saved.items():
            parent, _, name = key.rpartition(".")
            if parent in sys.modules and vars(sys.modules[parent]).get(name) is sys.modules.get(key):
                delattr(sys.modules[parent], name)      # "from taxora.ui import x" reads the attribute, not sys.modules
                if value is not None:
                    setattr(sys.modules[parent], name, value)
            if value is None:
                sys.modules.pop(key, None)
            else:
                sys.modules[key] = value

    def test_icon_follows_edit_autosave_cancel_and_manual_save(self):
        self.assertEqual(self.app.save_icon_state(), "save")
        self.assertIsNotNone(self.app.status_icon)
        self.assertIsNotNone(self.app.save_icon_canvas)

        self.ws.open_client(self.path)
        self.app.refresh_forms()
        self.app.pick_form("1040")
        # An edit schedules autosave: the icon shows the saving state while the timer waits.
        self.app.entry.vals["1040:p1:1a"] = "50000"
        self.app._entry_changed()
        self.assertTrue(self.ws.dirty)
        self.assertEqual(self.app.save_icon_state(), "saving")
        # Autosave writes a revision: the icon changes to autosaved.
        self.app._autosave()
        self.assertFalse(self.ws.dirty)
        self.assertEqual(self.app.save_icon_state(), "autosaved")
        # A new edit that is cancelled before autosave shows unsaved.
        self.app.entry.vals["1040:p1:1a"] = "51000"
        self.app._entry_changed()
        self.app._cancel_autosave()
        self.assertEqual(self.app.save_icon_state(), "unsaved")
        # Manual save wins and shows saved.
        self.app.save()
        self.assertFalse(self.ws.dirty)
        self.assertEqual(self.app.save_icon_state(), "saved")
        # A further edit clears the saved badge.
        self.app.entry.vals["1040:p1:1a"] = "52000"
        self.app._entry_changed()
        self.assertEqual(self.app.save_icon_state(), "saving")
        self.app._cancel_autosave()
        self.assertEqual(self.app.save_icon_state(), "unsaved")

    def test_opening_a_client_resets_the_icon(self):
        self.ws.open_client(self.path)
        self.app.refresh_forms()
        self.app.pick_form("1040")
        self.app.entry.vals["1040:p1:1a"] = "1"
        self.app._entry_changed()
        self.app._autosave()
        self.assertEqual(self.app.save_icon_state(), "autosaved")
        self.app._clear_entry()
        self.app._open_path(self.path)
        self.assertIn(self.app.save_icon_state(), ("save", "unsaved"))


@unittest.skipUnless(HAVE_TK, "needs Tk and a display")
class RealTkIconTests(unittest.TestCase):
    def test_icons_are_drawn_on_real_canvases(self):
        from taxora.ui.workspace import WorkspaceApp

        tmp = tempfile.TemporaryDirectory()
        ws = Workspace(tmp.name, preparer="AB")
        path = ws.create_client(number="9", code="ICO", name="Icon Tk", entity="1040")
        root = tk.Tk()
        try:
            app = WorkspaceApp(root, ws)
            self.assertEqual(app.save_icon_state(), "save")
            self.assertTrue(app.status_icon.find_all())
            self.assertTrue(app.save_icon_canvas.find_all())
            ws.open_client(path)
            app.refresh_forms()
            app.pick_form("1040")
            ws.set_value("1040", "1040:p1:1a", "50000")
            app._entry_changed()
            root.update_idletasks()
            self.assertEqual(app.save_icon_state(), "saving")
            self.assertTrue(app.status_icon.find_all())
            app._autosave()
            root.update_idletasks()
            self.assertEqual(app.save_icon_state(), "autosaved")
        finally:
            root.destroy()
            ws.close()
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
