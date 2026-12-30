"""Forms search by plain field names, source labels and the v1.0 scope footer (mocked Tk)."""
import importlib
import os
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
    return importlib.import_module("taxora.ui.workspace"), tkmod


class SourceSearchTests(unittest.TestCase):
    def setUp(self):
        self.keys = ("tkinter", "tkinter.ttk", "tkinter.filedialog", "tkinter.messagebox",
                     "taxora.ui.return_entry_screen", "taxora.ui.diagnostics_panel", "taxora.ui_theme",
                     "taxora.ui.workspace")
        self.saved = {k: sys.modules.get(k) for k in self.keys}
        self.view, self.tk = _load_view()
        self.view._Scrolled = FakeScrolled
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Workspace(self.tmp.name, preparer="AB")
        self.path = self.ws.create_client(number="11", code="SRC", name="Search Test", entity="1040")
        self.ws.open_client(self.path)
        self.app = self.view.WorkspaceApp(mock.MagicMock(), self.ws)
        self.app.refresh_forms()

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

    def test_plain_name_search_finds_the_1040_wage_field_and_focuses_it(self):
        # The mocked Tk StringVar is not a real string, so give get() the typed text.
        self.app.form_filter.get.return_value = "wages"
        self.app.form_list.reset_mock()
        self.app._render_form_list()
        self.assertIn("1040", self.app.form_keys)
        labels = [call.args[1] for call in self.app.form_list.insert.call_args_list if len(call.args) > 1]
        self.assertEqual(len(labels), len(self.app.form_keys))
        self.assertTrue(any("wage" in label.lower() for label in labels), labels)
        self.assertTrue(any("W-2" in label for label in labels), labels)
        self.app.pick_form("1040")
        self.assertEqual((self.app.entry_form, self.app.entry.focused), ("1040", "1040:p1:1a"))

    def test_title_search_still_matches_form_titles(self):
        self.app.form_filter.get.return_value = "Schedule C"
        self.app._render_form_list()
        self.assertIn("1040sc", self.app.form_keys)
        self.assertNotIn("1040", self.app.form_keys)

    def test_scope_footer_follows_the_release_switch(self):
        # State workpapers are on by default (TAXORA_STATES unset); off only when switched off.
        texts = [call.kwargs.get("text") for call in self.tk.ttk.Label.call_args_list]
        self.assertIn("Tax year 2025 · Federal and states", texts)
        old = os.environ.get("TAXORA_STATES")
        os.environ["TAXORA_STATES"] = "0"
        try:
            self.tk.ttk.Label.reset_mock()
            self.view.WorkspaceApp(mock.MagicMock(), self.ws)
            off_texts = [call.kwargs.get("text") for call in self.tk.ttk.Label.call_args_list]
            self.assertIn("Tax year 2025 · Federal", off_texts)
            self.assertNotIn("Tax year 2025 · Federal and states", off_texts)
        finally:
            if old is None:
                os.environ.pop("TAXORA_STATES", None)
            else:
                os.environ["TAXORA_STATES"] = old

    def test_scope_footer_reads_the_environment_when_states_are_enabled(self):
        old = os.environ.get("TAXORA_STATES")
        os.environ["TAXORA_STATES"] = "1"
        try:
            self.tk.ttk.Label.reset_mock()
            self.view.WorkspaceApp(mock.MagicMock(), self.ws)
            texts = [call.kwargs.get("text") for call in self.tk.ttk.Label.call_args_list]
            self.assertIn("Tax year 2025 · Federal and states", texts)
        finally:
            if old is None:
                os.environ.pop("TAXORA_STATES", None)
            else:
                os.environ["TAXORA_STATES"] = old


if __name__ == "__main__":
    unittest.main()
