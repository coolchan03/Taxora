"""The Print screen's partner K-1 loader (needs Tk and a display; skipped otherwise)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import tkinter as tk
    root = tk.Tk()
    root.destroy()
    HAVE_TK = True
except Exception:
    HAVE_TK = False


@unittest.skipUnless(HAVE_TK, "needs Tk and a display")
class K1ButtonTests(unittest.TestCase):
    def test_loader_stores_one_instance_per_partner_and_lists_the_form(self):
        from taxora.ui import workspace as ui
        from taxora.workspace import Workspace
        tmp = tempfile.mkdtemp()
        res = {"schema": "taxora/partnership-allocation-workpaper/1", "owners": {
            "P1": {"box_candidates": {"1": "6000.00"}}, "P2": {"box_candidates": {"1": "4000.00"}}}}
        f = Path(tmp) / "alloc.json"
        f.write_text(json.dumps(res), encoding="utf-8")
        ws = Workspace(tmp, preparer="AB", backup_key=bytes(range(32)))
        ws.create_client(number="3001", code="PART", name="Example Partnership", entity="1065")
        ws.open_client(ws.clients()[0][0]["path"])
        root = tk.Tk()
        try:
            app = ui.WorkspaceApp(root, ws)
            answers = iter(["00-0000000", "Example Partnership", "000-00-0001", "Pat One",
                            "J.profit=25/25, D=yes, 16=yes, 22=yes, 23=yes",
                            "000-00-0002", "Sam Two", ""])
            with mock.patch.object(ui.filedialog, "askopenfilename", return_value=str(f)), \
                 mock.patch.object(ui.messagebox, "askyesno", return_value=True), \
                 mock.patch.object(ui.simpledialog, "askstring", side_effect=lambda *a, **k: next(answers)):
                app.load_k1s()
            inst = ws.print_instances("1065sk1")
            self.assertEqual(len(inst), 2)
            self.assertEqual(inst[1][(1, "F")], "Sam Two")
            self.assertEqual(inst[0][(1, "1")], "6000.00")
            self.assertEqual(inst[0][(1, "J.profit.begin")], "25.000000")
            for line in ("D.ptp", "16", "22", "23"):
                self.assertEqual(inst[0][(1, line)], "X")
            self.assertIn("1065sk1", app.print_checks)
        finally:
            root.destroy()
            ws.close()

    def test_loader_handles_an_s_corporation_allocation(self):
        from taxora.ui import workspace as ui
        from taxora.workspace import Workspace
        tmp = tempfile.mkdtemp()
        res = {"schema": "taxora/scorp-allocation-workpaper/1", "component_reconciled": True, "unhandled_items": [], "owners": {
            "S1": {"box_candidates": {"1": "6000.00", "16d": "500.00"}}, "S2": {"box_candidates": {"1": "4000.00"}}}}
        f = Path(tmp) / "alloc.json"
        f.write_text(json.dumps(res), encoding="utf-8")
        ws = Workspace(tmp, preparer="AB", backup_key=bytes(range(32)))
        ws.create_client(number="3002", code="SCORP", name="Example S Corp", entity="1120-S")
        ws.open_client(ws.clients()[0][0]["path"])
        root = tk.Tk()
        try:
            app = ui.WorkspaceApp(root, ws)
            answers = iter(["00-0000000", "Example S Corp", "000-00-0001", "Pat One", "", "000-00-0002", "Sam Two", ""])
            with mock.patch.object(ui.filedialog, "askopenfilename", return_value=str(f)), \
                 mock.patch.object(ui.messagebox, "askyesno", return_value=True), \
                 mock.patch.object(ui.simpledialog, "askstring", side_effect=lambda *a, **k: next(answers)):
                app.load_k1s()
            inst = ws.print_instances("1120ssk")
            self.assertEqual(len(inst), 2)
            self.assertEqual(inst[1][(1, "F1")], "Sam Two")
            self.assertEqual((inst[0][(1, "16.1.code")], inst[0][(1, "16.1.amount")]), ("D", "500.00"))
            self.assertIn("1120ssk", app.print_checks)
        finally:
            root.destroy()
            ws.close()


if __name__ == "__main__":
    unittest.main()
