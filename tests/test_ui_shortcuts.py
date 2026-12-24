"""The workspace's keyboard shortcuts on real Tk: a callback error here is silent in the installed app."""
import tempfile
import tkinter as tk
import unittest

from taxora.workspace import Workspace


class ShortcutTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"no display: {exc}")
        self.addCleanup(self.root.destroy)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        from taxora.ui.workspace import WorkspaceApp
        ws = Workspace(folder.name)
        ws.create_client(number="S-1", code="S", name="Synthetic One", entity="1040")
        self.app = WorkspaceApp(self.root, ws)
        self.addCleanup(lambda: ws.close() if ws.store is not None else None)
        self.errors = []
        self.root.report_callback_exception = lambda kind, value, trace: self.errors.append(value)
        self.root.update()

    def press(self, keys):
        self.root.focus_force()
        self.root.event_generate(keys)
        self.root.update()
        self.assertEqual(self.errors, [], keys)

    def test_client_can_be_found_and_opened_without_a_mouse(self):
        self.press("<Control-f>")       # refused in words, not an exception
        self.assertIn("Open a client first", self.app.status.get())
        self.press("<Control-Key-7>")
        self.press("<Control-o>")
        self.assertEqual(self.app.current_screen, "Clients")
        self.assertEqual(self.app.client_tree.selection(), self.app.client_tree.get_children())
        self.assertEqual(self.app.client_tree.focus(), self.app.client_tree.get_children()[0])
        self.app.open_selected()
        self.assertEqual(self.app.current_screen, "Forms")
        self.press("<Control-Key-1>")
        self.press("<Control-f>")
        self.assertEqual(self.app.current_screen, "Forms")

    def test_calculate_opens_over_the_window(self):
        self.app._open_path(next(iter(self.app.client_paths.values())))
        self.root.geometry("+300+200")
        self.root.update()
        self.app.pick_form("4952")
        self.app.open_calculation()
        self.root.update()
        box = next(w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel))
        self.assertGreater(box.winfo_rootx(), self.root.winfo_rootx())
        self.assertGreater(box.winfo_rooty(), self.root.winfo_rooty())


if __name__ == "__main__":
    unittest.main()
