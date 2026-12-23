"""The workspace window writes back only fields the preparer changed (needs Tk and a display; skipped otherwise)."""
import tempfile
import unittest

try:
    import tkinter as tk
    root = tk.Tk()
    root.destroy()
    HAVE_TK = True
except Exception:  # no tkinter or no display
    HAVE_TK = False


@unittest.skipUnless(HAVE_TK, "needs Tk and a display")
class EntryFlushTests(unittest.TestCase):
    def test_values_set_outside_the_screen_survive_screen_switches(self):
        from taxora.ui.workspace import WorkspaceApp
        from taxora.workspace import Workspace
        ws = Workspace(tempfile.mkdtemp())
        ws.create_client(number="1", code="T", name="Test, T", entity="1040")
        path = ws.clients()[0][0]["path"]
        root = tk.Tk()
        try:
            app = WorkspaceApp(root, ws)
            ws.open_client(path)
            app.pick_form("1040")
            ws.set_value("1040", "1040:p1:1a", "50000")      # e.g. a calculation result arriving while the screen is open
            app.pick_form("1040sc")
            self.assertEqual(ws.values("1040").get("1040:p1:1a"), "50000")
        finally:
            root.destroy()

    def test_search_waits_for_a_pause_and_window_fits_the_screen(self):
        import time
        from taxora.ui.workspace import WorkspaceApp
        from taxora.workspace import Workspace
        ws = Workspace(tempfile.mkdtemp())
        path = ws.create_client(number="1", code="T", name="Test, T", entity="1040")
        root = tk.Tk()
        root.winfo_screenwidth, root.winfo_screenheight = lambda: 1024, lambda: 768
        try:
            app = WorkspaceApp(root, ws)
            root.update()
            self.assertLessEqual((root.winfo_width(), root.winfo_height()), (1024, 768))
            self.assertLessEqual(root.winfo_height(), 768)
            app._client_opened(ws.open_client(path))
            before, calls, real = list(app.form_keys), [], app._render_form_list
            app._render_form_list = lambda: (calls.append(1), real())
            for end in range(1, 6):
                app.form_filter.set("wages"[:end])
                root.update()
            self.assertEqual((calls, app.form_keys), ([], before))
            end = time.monotonic() + 5
            while not calls and time.monotonic() < end:
                root.update()
                time.sleep(0.02)
            self.assertEqual(calls, [1])
            self.assertNotEqual(app.form_keys, before)
        finally:
            root.destroy()

    def test_entry_boxes_stay_inside_the_window(self):
        from tkinter import ttk
        from taxora.ui.workspace import WorkspaceApp
        from taxora.workspace import Workspace
        ws = Workspace(tempfile.mkdtemp())
        ws.create_client(number="1", code="T", name="Test, T", entity="1040")
        root = tk.Tk()
        try:
            root.geometry("1100x760")
            app = WorkspaceApp(root, ws)
            ws.open_client(ws.clients()[0][0]["path"])
            app.show("Forms")
            app.pick_form("1040")
            root.update()
            root.update()
            right = root.winfo_rootx() + root.winfo_width()
            entries = []

            def walk(widget):
                for child in widget.winfo_children():
                    if isinstance(child, ttk.Entry):
                        entries.append(child)
                    walk(child)
            walk(app.form_host)
            self.assertTrue(entries)
            self.assertTrue(all(e.winfo_rootx() + e.winfo_width() <= right for e in entries[:20]))
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
