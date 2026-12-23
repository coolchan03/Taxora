"""Live preview: figures in memory, refusals, and the Tk panel (synthetic data; official blanks are used when present)."""
import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path

from taxora import preview
from taxora.workspace import Workspace

LIBRARY = Path(os.environ.get("TAXORA_FORM_LIBRARY", "no-library"))
HAVE = (LIBRARY / "f1040--2025.pdf").is_file()


class Case(unittest.TestCase):
    library = LIBRARY

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ws = Workspace(self.tmp.name, template_dir=self.library)
        self.ws.open_client(self.ws.create_client(number="1", code="S", name="Pat Sample", entity="1040"))
        self.addCleanup(self.ws.close)


class Refusals(Case):
    library = Path(tempfile.gettempdir()) / "taxora-no-library"

    def test_nothing_entered_an_entry_problem_and_a_missing_blank(self):
        with self.assertRaisesRegex(preview.PreviewError, "Nothing is entered"):
            preview.job(self.ws, "1040")
        self.ws.set_value("1040", "1040:p1:1a", "12x")
        with self.assertRaisesRegex(preview.PreviewError, "until this is fixed"):
            preview.job(self.ws, "1040")
        self.ws.set_value("1040", "1040:p1:1a", "12")
        with self.assertRaisesRegex(preview.PreviewError, "not in the form library"):
            preview.fill(preview.job(self.ws, "1040"))

    def test_a_problem_on_another_form_does_not_stop_this_one(self):
        self.ws.set_value("1040", "1040:p1:1a", "12")
        self.ws.set_value("1040sc", "1040sc:p1:1", "zz")
        self.assertEqual(preview.job(self.ws, "1040").form, "1040")


class Targets(Case):
    def test_grid_entries_find_their_lines(self):
        from taxora.entry_grids import GRIDS
        r = self.ws.set_grid("w2", [{"1": "5"}])
        self.assertEqual(preview.entry_target("w2", 0, GRIDS["w2"].part("1"), r), ("1040", 0, None, "1a"))
        self.assertIsNone(preview.entry_target("w2", 0, GRIDS["w2"].part("3"), r))
        self.assertEqual(preview.entry_target("rentals", 4, GRIDS["rentals"].part("3"), r), ("1040se", 1, 1, "w16"))


@unittest.skipUnless(HAVE, "the official blanks are not on this computer")
class Pages(Case):
    def test_fills_in_memory_and_leaves_no_trace(self):
        self.ws.set_grid("rentals", [{"address": f"{n} Sample St", "3": "10"} for n in range(4)])
        before, audit = sorted(Path(self.tmp.name).rglob("*")), len(self.ws.audit())
        j = preview.job(self.ws, "1040se", 1)
        self.assertEqual((j.sheet, j.sheets), (1, 2))
        image, pages = preview.page_image(preview.fill(j), 0, 1.0)
        self.assertEqual((image.width, pages), (612, 2))
        self.assertEqual((sorted(Path(self.tmp.name).rglob("*")), len(self.ws.audit())), (before, audit))

    def test_line_box(self):
        page, x0, y0, x1, y1 = preview.line_box(LIBRARY, "1040", 2025, 1, "1a")
        self.assertEqual(page, 0)
        self.assertTrue(0.7 < x0 < x1 < 1 and 0 < y0 < y1 < 1)

    def test_the_print_set_carries_the_further_sheets(self):
        self.ws.set_grid("rentals", [{"address": f"{n} Sample St", "3": "10"} for n in range(4)])
        self.ws.set_value("1040", "1040:p1:1a", "1.00")
        _pdf, manifest = self.ws.print_set(["1040", "1040se"])
        self.assertEqual([f["instance"] for f in manifest["forms"] if f["form"] == "1040se"], [1, 2])

    def test_panel(self):
        from taxora.ui.preview_panel import PreviewPanel
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        self.addCleanup(root.destroy)
        self.ws.set_grid("w2", [{"1": "50"}])
        panel = PreviewPanel(root, self.ws)
        panel.pack(fill="both", expand=True)

        def wait(test):
            end = time.time() + 20
            while time.time() < end and not test():
                root.update()
                time.sleep(0.02)
            self.assertTrue(test())

        panel.show("1040", line="1a")
        wait(lambda: panel.photo is not None)
        self.assertEqual(len([i for i in panel.canvas.find_all() if panel.canvas.type(i) == "rectangle"]), 1)
        panel.turn(1)
        wait(lambda: "Page 2 of 2" in panel.where.cget("text"))
        self.ws.set_value("1040", "1040:p1:1a", "bad")
        panel.refresh()
        wait(lambda: panel.photo is None and "until this is fixed" in panel.message.cget("text"))


if __name__ == "__main__":
    unittest.main()
