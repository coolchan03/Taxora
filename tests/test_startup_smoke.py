"""Windows desktop startup smoke test (checklist 16.1).

Import-level checks always run. The window-construction check runs only when a
display is available; otherwise it is skipped and the skip reason is reported.
"""
import pathlib
import re
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
ENTRY_MODULE = "taxora.__main__"


def _display_error():
    """Return None if Tk can open a root window, else the error text."""
    try:
        import tkinter
    except ImportError as exc:
        return "tkinter unavailable: " + str(exc)
    try:
        root = tkinter.Tk()
    except tkinter.TclError as exc:
        return "no display: " + str(exc)
    root.destroy()
    return None


class DesktopEntryImportTests(unittest.TestCase):
    def test_entry_module_imports_without_display(self):
        module = __import__(ENTRY_MODULE, fromlist=["main"])
        self.assertTrue(callable(getattr(module, "main", None)))

    def test_ui_launch_function_exists(self):
        try:
            from taxora import ui
        except ImportError as exc:
            self.skipTest(f"tkinter unavailable: {exc}")
        self.assertTrue(callable(getattr(ui, "launch", None)))
        self.assertTrue(callable(getattr(ui, "TaxoraApp", None)))

    def test_launcher_runs_the_same_entry_module(self):
        text = (REPO / "Launch_Taxora.cmd").read_text(encoding="ascii", errors="replace")
        match = re.search(r"python\s+-B\s+-m\s+(\S+)", text)
        self.assertIsNotNone(match, "Launch_Taxora.cmd must run python -B -m <module>")
        self.assertEqual(match.group(1), "taxora")
        self.assertEqual(ENTRY_MODULE, "taxora.__main__")


class DesktopWindowSmokeTests(unittest.TestCase):
    def setUp(self):
        reason = _display_error()
        if reason is not None:
            self.skipTest("Desktop window check skipped: " + reason)

    def test_main_window_constructs_and_destroys(self):
        import tkinter
        from taxora.ui import TaxoraApp
        root = tkinter.Tk()
        app = None
        try:
            with tempfile.TemporaryDirectory() as workspace:
                app = TaxoraApp(root, pathlib.Path(workspace), demo=False)
                root.update_idletasks()
                self.assertTrue(root.winfo_exists())
        finally:
            calc = getattr(app, "calculator", None)
            if calc is not None:
                calc.close()
            root.destroy()


if __name__ == "__main__":
    unittest.main()
