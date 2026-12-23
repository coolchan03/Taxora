"""A cell still being typed in when the preparer saves or closes is kept."""
import tempfile
import tkinter as tk
import unittest
from unittest import mock

from taxora.workspace import Workspace

try:
    _root = tk.Tk()
    _root.destroy()
    HAVE_TK = True
except tk.TclError:
    HAVE_TK = False


@unittest.skipUnless(HAVE_TK, "needs Tk and a display")
class PendingCellTests(unittest.TestCase):
    def setUp(self):
        from taxora.ui.workspace import WorkspaceApp
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.ws = Workspace(folder.name)
        self.path = self.ws.create_client(number="1", code="S", name="Synthetic One", entity="1040")
        self.root = tk.Tk()
        self.addCleanup(self._destroy)
        self.app = WorkspaceApp(self.root, self.ws)
        self.ws.open_client(self.path)
        self.app.refresh_forms()
        self.app.show("Forms")
        self.app.pick_grid("w2")
        self.root.update()
        grid = self.app.grid
        column = next(i for i, part in enumerate(grid.columns) if part.id == "1")
        grid.select(0, column)
        grid.editor_var.set("51234.00")            # typed, not yet left with Tab or Enter

    def _destroy(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def test_save_keeps_it(self):
        self.app.save()
        self.assertFalse(self.ws.dirty)
        self.assertEqual(self.ws.values("1040")["1040:p1:1a"], "51234.00")

    def test_close_keeps_it(self):
        with mock.patch("taxora.ui.workspace.messagebox.askyesnocancel", return_value=True) as ask:
            self.app.on_close()
        ask.assert_called_once()
        again = Workspace(self.ws.folder)
        again.open_client(self.path)
        self.addCleanup(again.close)
        self.assertEqual(again.values("1040")["1040:p1:1a"], "51234.00")


if __name__ == "__main__":
    unittest.main()
