"""Entry screen logic for the DRAFT Form 1040 view, wired to the chain. Synthetic values only."""
import unittest

from taxora import individual_return_ui as ui
from taxora.form1040_chain import ChainError

SAMPLE_1 = {
    "1z": "100000.00", "2b": "1000.00", "3b": "500.00", "4b": "0", "5b": "0", "6b": "0",
    "7a": "2000.00", "8": "0", "10": "3000.00", "12e": "15750.00", "13a": "0", "13b": "0",
    "16": "10000.00", "17": "0", "19": "0", "20": "0", "23": "0", "25d": "12000.00",
    "26": "0", "27a": "0", "28": "0", "29": "0", "30": "0", "31": "0",
}


class CollectValuesTests(unittest.TestCase):
    def test_blank_entries_are_omitted_not_zeroed(self):
        self.assertEqual(ui.collect_values({"1a": " 100.00 ", "2b": "", "24": "   "}), {"1a": "100.00"})

    def test_none_entries_are_omitted(self):
        self.assertEqual(ui.collect_values({"1a": None}), {})


class SampleReturnEndToEndTests(unittest.TestCase):
    def test_sample_1_entry_prints_chain_results_as_draft(self):
        # Sample 1 (synthetic): 9 = 103500.00; 11a = 100500.00; 15 = 84750.00; 24 = 10000.00;
        # 33 = 12000.00; 34 (overpaid) = 2000.00; 37 (owed) = 0.00.
        text = ui.draft_text(SAMPLE_1)
        self.assertTrue(text.startswith(ui.draft_print.BANNER))
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("100500.00", text)
        self.assertIn("84750.00", text)
        self.assertIn("2000.00", text)
        self.assertIn("Add lines 1z, 2b, 3b, 4b, 5b, 6b, 7a, and 8", text)


class RefusalTests(unittest.TestCase):
    def test_missing_chain_input_is_refused(self):
        entries = dict(SAMPLE_1)
        del entries["16"]
        with self.assertRaises(ChainError):
            ui.draft_text(entries)

    def test_entering_a_computed_line_is_refused(self):
        with self.assertRaises(ui.DraftEntryError) as ctx:
            ui.draft_text({**SAMPLE_1, "24": "1.00"})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040")
        self.assertEqual(ctx.exception.diagnostic.line, "entry")

    def test_unknown_line_is_refused(self):
        with self.assertRaises(Exception):
            ui.draft_text({**SAMPLE_1, "99": "1.00"})

    def test_bad_amount_is_refused(self):
        with self.assertRaises(ValueError):
            ui.draft_text({**SAMPLE_1, "2a": "1.234"})


class ScreenTests(unittest.TestCase):
    def test_screen_shows_sample_1_draft_when_display_is_available(self):
        import tkinter as tk
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"No display: {exc}")
        root.withdraw()
        try:
            screen = ui.DraftScreen(root)
            for line, value in SAMPLE_1.items():
                screen._vars[line].set(value)
            text = screen.show()
            self.assertIn("DRAFT - NOT FOR FILING", text)
            self.assertIn("100500.00", screen.output.get("1.0", tk.END))
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()


import os
import tempfile

from taxora import storage


SCHEDULE_C_SAMPLE = {
    "schc_gross": "50000.00", "schc_returns": "0", "schc_cogs": "0",
    "schc_other_exp": "10000.00", "schc_office": "0",
}


class ScheduleCAndDraftTests(unittest.TestCase):
    def test_schedule_c_profit_feeds_form1040_line8(self):
        # Schedule C line 31 = 50000 - 10000 = 40000.00 becomes Form 1040 line 8
        entries = {**SAMPLE_1, "8": "", **SCHEDULE_C_SAMPLE}
        entries.pop("8", None)
        values = ui.build_values(entries)
        self.assertEqual(values["8"], "40000.00")
        self.assertEqual(values["9"], "143500.00")  # 1z 100000 + 2b 1000 + 3b 500 + 7a 2000 + 8 40000

    def test_typed_line8_with_schedule_c_is_refused(self):
        with self.assertRaises(ui.DraftEntryError):
            ui.build_values({**SAMPLE_1, **SCHEDULE_C_SAMPLE})  # SAMPLE_1 has typed line 8 = 0

    def test_partial_schedule_c_is_refused(self):
        entries = {**SAMPLE_1, "schc_gross": "1000.00"}
        entries.pop("8", None)
        with self.assertRaises(ui.DraftEntryError):
            ui.build_values(entries)


class SaveAndReopenTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "sample1.taxora")

    def tearDown(self):
        self._tmp.cleanup()

    def test_save_then_reopen_returns_same_entries(self):
        entries = {**SAMPLE_1, "dep_children": "1", "dep_other": "0", "1a": "", **SCHEDULE_C_SAMPLE}
        entries.pop("8", None)
        ui.save_entries(self.path, 2025, entries)
        self.assertEqual(ui.open_entries(self.path, 2025), entries)

    def test_second_save_increments_revision(self):
        ui.save_entries(self.path, 2025, SAMPLE_1)
        ui.save_entries(self.path, 2025, {**SAMPLE_1, "2b": "1500.00"})
        with storage.ClientStore(self.path) as store:
            self.assertEqual(store.get_draft(2025)["revision"], 2)

    def test_reopen_missing_year_returns_none(self):
        ui.save_entries(self.path, 2025, SAMPLE_1)
        self.assertIsNone(ui.open_entries(self.path, 2024))
