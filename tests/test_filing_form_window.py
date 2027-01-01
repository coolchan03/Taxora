"""The typed Form 1040 filing copy in the desktop app. Skipped without a display."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_individual_filing as cases  # noqa: E402

from taxora import individual_filing_form as form  # noqa: E402

DIALOGS = "taxora.ui.filing_form_window."


class FilingFormWindowTests(unittest.TestCase):
    def setUp(self):
        try:
            import tkinter as tk
        except ImportError:
            self.skipTest("no Tk")
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        self.addCleanup(self.root.destroy)
        from taxora.ui.filing_form_window import FilingFormWindow
        self.saved = []
        self.window = FilingFormWindow(self.root, self.saved.append)

    def title(self, text):
        return next(i for i, s in enumerate(self.window.screens) if s["title"] == text)

    def load(self, q):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.json"
            path.write_text(json.dumps(q), encoding="utf-8")
            with mock.patch(DIALOGS + "filedialog.askopenfilename", return_value=str(path)):
                self.window.load()

    def save(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.json"
            with mock.patch(DIALOGS + "filedialog.asksaveasfilename", return_value=str(path)):
                self.window.save()
            return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def test_every_section_draws_and_a_loaded_return_saves_unchanged(self):
        for q in (cases.limited_landlord(), cases.old_driver(), cases.couple_eic(), cases.investor()):
            self.load(q)
            for index in self.window._open_sections():
                self.window.show(index)
                self.root.update_idletasks()
            self.assertEqual(self.save(), q)
            self.assertFalse(self.window.changed)
        self.assertEqual(len(self.saved), 4)

    def test_typing_changes_the_return(self):
        self.load(cases.single())
        self.window.show(self.title("Wages, interest and payments"))
        self.window.vars["income.wages"].set("51000")
        self.assertTrue(self.window.changed)
        self.assertEqual(self.save()["income"]["wages"], "51000")

    def test_a_choice_shows_the_questions_that_depend_on_it(self):
        self.load(cases.single())
        shown = lambda: self.window.fields["spouse.first"].winfo_manager() != ""
        self.window.show(0)
        self.assertFalse(shown())
        self.window.vars["filing_status"].set("Married filing jointly")
        self.assertEqual(self.window.values["fields"]["filing_status"], "mfj")
        self.assertTrue(shown())

    def test_rows_are_added_up_to_the_limit_and_removed(self):
        self.load(cases.single())
        self.window.show(self.title("Rental property (Schedule E)"))
        self.window.vars["gate.rentals"].set("Yes")
        for _ in range(5):
            self.window.add_row("rentals.properties")
        rows = self.window.values["tables"]["rentals.properties"]
        self.assertEqual(len(rows), 3)
        rows[1]["rents"] = "7"
        self.window.remove_row("rentals.properties", 0)
        self.assertEqual([row.get("rents") for row in self.window.values["tables"]["rentals.properties"]], ["7", None])

    def test_saving_goes_to_the_first_question_left_blank(self):
        self.load(cases.single())
        self.window.values["fields"]["confirm.foreign_accounts"] = ""
        self.window.show(0)
        self.assertIsNone(self.save())
        self.assertEqual(self.window.index, len(self.window.screens) - 1)
        self.assertIn("1 question", self.window.status.cget("text"))
        self.window.answer_no()
        self.assertEqual(self.save(), cases.single())

    def test_closing_asks_before_losing_what_was_typed(self):
        self.window.vars["taxpayer.first"].set("Sam")
        with mock.patch(DIALOGS + "messagebox.askyesno", return_value=False) as asked:
            self.window.close()
        asked.assert_called_once()
        self.assertTrue(self.window.top.winfo_exists())
        with mock.patch(DIALOGS + "messagebox.askyesno", return_value=True):
            self.window.close()
        self.assertFalse(self.window.top.winfo_exists())

    def test_the_saved_file_becomes_the_return_to_draft(self):
        from taxora.ui.filing_window import FilingWindow
        window = FilingWindow(self.root)
        window.use_typed("typed.json")
        self.assertEqual((window.source.get(), window.key()), ("typed.json", "1040"))


if __name__ == "__main__":
    unittest.main()
