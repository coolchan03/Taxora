"""Form 6765 Section G entry, storage and printing values (synthetic data only)."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from taxora import workspace as view
from taxora.workspace import Workspace

try:
    import tkinter as tk
    tk.Tk().destroy()
    HAVE_TK = True
except Exception:
    HAVE_TK = False

COMPONENT = {"name": "Synthetic widget", "ein": "12-3456789", "pba": "541511", "type": "Product",
             "wages_research": "1000", "supplies": "200"}
INPUTS = {"components": [COMPONENT], "reviewed": True}


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        (folder / "Form Library").mkdir()
        self.ws = Workspace(folder, preparer="Tester")
        self.path = self.ws.create_client(number="1", code="SYN", name="Synthetic Co", entity="1120")
        self.ws.open_client(self.path)
        self.addCleanup(self.ws.close)


class StorageTests(Base):
    def test_saved_and_merged_into_print_values(self):
        self.ws.set_section_g(INPUTS)
        self.ws.save()
        self.ws.open_client(self.path)
        self.assertEqual(self.ws.section_g_inputs()["components"][0]["name"], "Synthetic widget")
        values = self.ws._with_section_g({})
        self.assertEqual(values[(2, "48")], "1200.00")
        self.assertEqual(values[(3, "49c.r1")], "Synthetic widget")
        self.assertEqual(values[(4, "50.r1")], "1000.00")
        with self.assertRaisesRegex(ValueError, "typed as"):
            self.ws._with_section_g({(2, "48"): "5.00"})

    def test_refused_entries_are_not_stored(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            self.ws.set_section_g({**INPUTS, "reviewed": False})
        self.assertEqual(self.ws.section_g_inputs(), {})

    def test_print_set_includes_section_g(self):
        self.ws.set_section_g(INPUTS)
        name = next(f.name for s in view.form_screens.sections_for("1120") for f in s.fields
                    if f.name.endswith(":1a"))
        self.ws.set_value("1120", name, "10")
        seen = {}

        def fake(primary, chosen, *_a, **_k):
            seen.update(chosen)
            return b"%PDF", {"forms": [], "pages": 0}

        with mock.patch.object(view, "build_print_set", fake), \
                mock.patch.object(view.form_library, "status", return_value={}):
            self.ws.print_set(["1120", "6765"])
        sheets = seen["6765"] if isinstance(seen["6765"], list) else [seen["6765"]]   # build_print_set takes either
        self.assertEqual([sheet[(2, "42")] for sheet in sheets], ["1000.00"])


@unittest.skipUnless(HAVE_TK, "needs Tk and a display")
class DialogTests(Base):
    def test_add_and_save_from_forms_screen(self):
        from taxora.ui.workspace import WorkspaceApp
        root = tk.Tk()
        self.addCleanup(root.destroy)
        app = WorkspaceApp(root, self.ws)
        app.refresh_forms()
        app.pick_form("6765")
        dialog = app.open_section_g()
        for key, value in COMPONENT.items():
            dialog.vars[key].set(value)
        dialog.add()
        dialog.save()
        self.assertIn("reviewed", dialog.message.cget("text"))
        dialog.reviewed.set(True)
        dialog.save()
        self.assertEqual(len(self.ws.section_g_inputs()["components"]), 1)
        self.assertFalse(self.ws.dirty)


if __name__ == "__main__":
    unittest.main()
