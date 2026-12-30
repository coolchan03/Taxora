"""Approvals screen on a real Tk display (skipped without one). Synthetic data only."""
import tempfile
import unittest
from unittest import mock

from taxora import approved_inputs as ai, draft_entries as de
from taxora.workspace import Workspace
from test_approved_inputs import DOC_A, report, w2


class ApprovalsScreenTest(unittest.TestCase):
    def test_keyboard_screen_approves_into_the_return(self):
        try:
            import tkinter as tk
        except ImportError as exc:
            self.skipTest(f"tkinter unavailable: {exc}")
        from taxora.ui import approvals_screen
        from taxora.ui.workspace import WorkspaceApp
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        self.addCleanup(root.destroy)
        root.withdraw()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ws = Workspace(tmp.name, template_dir=tmp.name)
        path = ws.create_client(number="1001", code="SYN", name="Synthetic", entity="1040")
        app = WorkspaceApp(root, ws)
        self.addCleanup(ws.close)
        app._open_path(path)
        de.stage_report(ai.store_for(ws), report(DOC_A, w2("100.00")))
        app.show("Approvals")
        self.assertEqual(len(app.approvals.tree.get_children()), 1)
        with mock.patch.object(approvals_screen.simpledialog, "askstring", return_value="Synthetic Reviewer"):
            app.approvals.approve()
        form, name = ai.field_for("1040:1a")
        self.assertEqual(ws.values(form)[name], "100.00")
        self.assertEqual(app.approvals.tree.item(app.approvals.tree.get_children()[0])["values"][0], "Approved")


if __name__ == "__main__":
    unittest.main()
