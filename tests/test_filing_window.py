"""Filing copies from the desktop app: the same engine as the terminal and web."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from taxora import filing_copy

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "examples" / "1040-filing-2025-synthetic.json"
BLANKS = (ROOT / "references" / "federal" / "irs" / "2025" / "f1040--2025.pdf").is_file()


class FilingCopyTests(unittest.TestCase):
    def test_bad_input_is_a_message_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "r.json"
            source.write_text("not json", encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                filing_copy.make("1040", source, Path(tmp) / "o.pdf")
            self.assertIn("Cannot continue", str(caught.exception))

    def test_approval_needs_a_draft_first(self):
        with self.assertRaises(ValueError):
            filing_copy.make("1040", SAMPLE, "unused.pdf", reviewer="A Reviewer")

    def test_unknown_blank_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp) / "x.pdf"
            other.write_bytes(b"%PDF-1.4")
            with self.assertRaises(ValueError):
                filing_copy.make("state", SAMPLE, Path(tmp) / "o.pdf", blanks=[other])

    @unittest.skipUnless(BLANKS, "official 2025 PDFs not downloaded")
    def test_draft_then_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "o.pdf"
            draft = filing_copy.make("1040", SAMPLE, target)
            self.assertTrue(draft["digest"] and target.is_file())
            final = filing_copy.make("1040", SAMPLE, target, reviewer="A Reviewer", digest=draft["digest"])
            self.assertEqual(final["digest"], "")


class FilingWindowTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def test_approve_stays_off_until_a_draft_of_these_inputs_exists(self):
        from taxora.ui.filing_window import FilingWindow

        window = FilingWindow(self.root)
        self.assertTrue(window.approve_button.instate(["disabled"]))
        window.source.set(str(SAMPLE))
        window.digest = "abc"
        window.refresh()
        self.assertTrue(window.approve_button.instate(["!disabled"]))
        window.source.set("another.json")        # changing an input voids the checked draft
        self.assertTrue(window.approve_button.instate(["disabled"]))


class EntryWindowTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def test_what_is_typed_is_saved_and_picked_up_by_the_filing_window(self):
        from unittest import mock
        from taxora.ui.entry_1040 import EntryWindow
        from taxora.ui.filing_window import FilingWindow

        window = FilingWindow(self.root)
        with tempfile.TemporaryDirectory() as tmp:
            target = str(Path(tmp) / "r.json")
            entry = EntryWindow(self.root, window.use_file)
            entry.vars["filing_status"].set("single")
            entry.vars["taxpayer.first"].set("Sam")
            with mock.patch("tkinter.filedialog.asksaveasfilename", return_value=target):
                entry.save()
            self.assertEqual(json.loads(Path(target).read_text())["taxpayer"]["first"], "Sam")
            self.assertEqual(window.source.get(), target)
