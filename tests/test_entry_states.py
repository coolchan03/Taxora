"""State entry screens: data-driven fields, the TAXORA_STATES switch and unverified labels."""
import inspect
import os
import tempfile
import unittest
from unittest import mock

from taxora import entry_state_tables, entry_states

ON = mock.patch.dict(os.environ, {"TAXORA_STATES": "1"})
OFF = mock.patch.dict(os.environ, {"TAXORA_STATES": ""})


class StateScreenTests(unittest.TestCase):
    def test_every_form_builds_a_screen_when_states_are_on(self):
        with ON:
            for key in entry_states.FORMS:
                with self.subTest(key=key):
                    self.assertTrue(entry_states.fields(key))

    def test_switch_off_refuses_every_form(self):
        with OFF:
            for key in entry_states.FORMS:
                with self.subTest(key=key):
                    with self.assertRaisesRegex(ValueError, "not active"):
                        entry_states.fields(key)
                    with self.assertRaisesRegex(ValueError, "not active"):
                        entry_states.compute(key, {})

    def test_unverified_states_are_labeled(self):
        for form in entry_states.FORMS.values():
            self.assertEqual(form.label.startswith("UNVERIFIED"), form.code in {"MI"}
                             or form.key in entry_states.UNVERIFIED_FORMS)

    def test_compute_runs_the_state_module(self):
        with ON:
            result = entry_states.compute("PA PA-40", {"taxpayer": "1a=50000", "use_tax": "0", "reviewed": "1"})
            rows = dict(entry_states.result_rows(result))
        self.assertEqual(rows["Line 12"], "1535")

    def test_county_code_is_passed_as_a_number(self):
        with ON:
            values = {"filing_status": "single", "federal_agi": "50000", "county": "49", "reviewed": "1"}
            self.assertTrue(entry_states.compute("IN IT-40", values))

    def test_bad_entries_are_refused_in_words(self):
        with ON:
            for values in ({}, {"taxpayer": "oops"}, {"nope": "1"}):
                with self.assertRaises(ValueError):
                    entry_states.compute("PA PA-40", values)

    def test_table_entries_have_named_boxes_and_no_json(self):
        with ON:
            for key, form in entry_states.FORMS.items():
                module, function = entry_states._function(form)
                source = inspect.getsource(function)
                for f in entry_states.fields(key):
                    if f.kind == "table":
                        self.assertTrue(entry_state_tables.leaves(f.table, f.name))
                    elif f"{f.name} or {{}}" in source or f"dict({f.name}" in source:
                        self.fail(f"{key} field {f.name} takes a table but has no named boxes")

    def test_boxes_reach_the_state_function(self):
        with ON:
            values = {"taxpayer.1a": "50000", "spouse.1a": "10000", "joint": "1", "use_tax": "0", "reviewed": "1"}
            self.assertEqual(entry_states.compute("PA PA-40", values)["1a"], 60000)
            ohio = {"filing_status": "single", "federal_agi": "30000", "exemptions": "1", "use_tax": "0", "reviewed": "1",
                    "credit_inputs.home_school.1.value": "300", "credit_inputs.home_school.2.value": "100"}
            self.assertEqual(entry_states.compute("OH IT 1040", ohio)["C14"], 350)
            miss = {"filing_status": "single", "income.38.taxpayer": "30000", "reviewed": "1"}
            # 30,000 - 2,300 standard - 6,000 exemption = 21,700; (21,700 - 10,000) x 4.4% = 514.80
            self.assertEqual(entry_states.compute("MS Form 80-105", miss)["17"], 515)

    def test_table_refusals(self):
        with ON:
            for name in ("taxpayer.99", "taxpayer.1a.x", "nope.1"):
                with self.assertRaisesRegex(ValueError, "no field"):
                    entry_states.compute("PA PA-40", {name: "1"})
            base = {"total_revenue": "3000000", "tx_gross_receipts": "1", "everywhere_gross_receipts": "1"}
            with self.assertRaisesRegex(ValueError, "both the name and the amount"):
                entry_states.compute("TX Franchise tax", {**base, "compensation_by_person.1.value": "5"})
            miss = {"filing_status": "single", "income.38.taxpayer": "30000", "reviewed": "1", "other_states.1.name": "TN"}
            with self.assertRaisesRegex(ValueError, "Income is required"):
                entry_states.compute("MS Form 80-105", miss)

    def test_saved_client_reopens_with_the_same_entries(self):
        from taxora.workspace import Workspace
        typed = {"filing_status": "single", "federal_agi": "30000", "credit_inputs.home_school.2.value": "300",
                 "additions": "0", "reviewed": "1", "use_tax": " 0 "}
        kept = {"filing_status": "single", "federal_agi": "30000", "credit_inputs.home_school.2.value": "300",
                "reviewed": "1", "use_tax": "0"}
        with ON, tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(tmp)
            path = ws.create_client(number="1", code="T", name="Test Client", entity="1040")
            ws.open_client(path)
            ws.set_state_entries("OH IT 1040", typed)
            self.assertTrue(ws.dirty)
            ws.save()
            ws.close()
            ws.open_client(path)
            self.assertEqual(ws.state_entries("OH IT 1040"), kept)
            self.assertEqual(ws.state_entries("PA PA-40"), {})
            with self.assertRaisesRegex(ValueError, "no field"):
                ws.set_state_entries("OH IT 1040", {"nope": "1"})
            ws.set_state_entries("OH IT 1040", {})
            self.assertEqual(ws.state_entries("OH IT 1040"), {})
            ws.close()

    def test_window_keeps_entries_with_the_right_client(self):
        try:
            import tkinter as tk
        except ImportError as exc:
            self.skipTest(f"tkinter unavailable: {exc}")
        from types import SimpleNamespace

        from taxora.ui.entry_states import StateScreen
        from taxora.workspace import Workspace
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        try:
            with ON, tempfile.TemporaryDirectory() as tmp:
                ws = Workspace(tmp)
                first = ws.create_client(number="1", code="A", name="Test One", entity="1040")
                second = ws.create_client(number="2", code="B", name="Test Two", entity="1040")
                ws.open_client(first)
                screen = StateScreen(root, SimpleNamespace(ws=ws, save=ws.save))
                screen.load("IA IA 1040")
                screen.vars["federal_agi"].set("41000")
                screen.vars["tuition_expenses.2.value"].set("900")
                screen.save()
                ws.open_client(second)
                screen.vars["federal_agi"].set("5")
                self.assertEqual(ws.state_entries("IA IA 1040"), {})
                screen.load("IA IA 1040")
                self.assertEqual(screen.vars["federal_agi"].get(), "")
                ws.open_client(first)
                screen.load("IA IA 1040")
                self.assertEqual(screen.vars["federal_agi"].get(), "41000")
                self.assertEqual(screen.vars["tuition_expenses.2.value"].get(), "900")
                ws.close()
        finally:
            root.destroy()

    def test_window_builds_and_calculates(self):
        try:
            import tkinter as tk
        except ImportError as exc:
            self.skipTest(f"tkinter unavailable: {exc}")

        from taxora.ui.entry_states import StateScreen
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        try:
            with ON:
                screen = StateScreen(root)
                for key in entry_states.FORMS:
                    screen.load(key)
                    self.assertEqual(screen.key, key)
                screen.load("PA PA-40")
                screen.vars["taxpayer.1a"].set("50000")
                screen.vars["use_tax"].set("0")
                screen.vars["reviewed"].set("1")
                screen.calculate()
                self.assertTrue(screen.tree.get_children())
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
