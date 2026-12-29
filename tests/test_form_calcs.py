import tempfile
import unittest

from taxora import form_calcs, form_screens
from taxora.workspace import Workspace

ANSWERS = {"4952": {"net_capital_gain": "0"}, "1120pol": {"kind": "political"}, "8868": {"return_type": "990-PF"},
           "4768": {"form": "706"}}


class FormCalcTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Workspace(tmp.name)
        path = self.ws.create_client(number="C1", code="C1", name="Synthetic", entity="1040", real_data=False)
        self.ws.open_client(path)
        self.addCleanup(self.ws.close)

    def set(self, form, line, text, page=1):
        self.ws.set_value(form, form_screens.field_name(form, page, line), text)

    def get(self, form, line, page=1):
        return self.ws.values(form).get(form_screens.field_name(form, page, line))

    def test_entry_lines_are_on_the_screen(self):
        for form, calc in form_calcs.CALCS.items():
            names = {f.line for s in form_screens.sections_for(form) for f in s.fields}
            self.assertEqual(set(calc.entry) - names, set(), form)

    def test_results_reach_the_screen_and_blank_entries_stay_blank(self):
        self.set("4952", "1", "900")
        self.set("4952", "4a", "400")
        self.ws.calculate("4952", ANSWERS["4952"], reviewed=True)
        self.assertEqual(self.get("4952", "3"), "900.00")
        self.assertEqual(self.get("4952", "8"), "400.00")
        self.assertIsNone(self.get("4952", "2"))

    def test_political_and_extension(self):
        self.set("1120pol", "1", "1100")
        self.ws.calculate("1120pol", ANSWERS["1120pol"], reviewed=True)
        self.assertEqual(self.get("1120pol", "20"), "210.00")
        self.set("8868", "3a", "500")
        self.set("8868", "3b", "100")
        self.ws.calculate("8868", ANSWERS["8868"], reviewed=True)
        self.assertEqual(self.get("8868", "3c"), "400.00")

    def test_refusal_changes_nothing(self):
        self.set("4952", "4a", "1")
        self.set("4952", "4b", "2")
        before = self.ws.values("4952")
        with self.assertRaises(ValueError):
            self.ws.calculate("4952", {}, reviewed=True)
        with self.assertRaises(ValueError):
            self.ws.calculate("4952", {}, reviewed=False)
        self.assertEqual(self.ws.values("4952"), before)

    def test_every_calc_runs_or_refuses_with_blank_entries(self):
        for form in form_calcs.CALCS:
            try:
                self.ws.calculate(form, ANSWERS.get(form, {}), reviewed=True)
            except ValueError as exc:
                self.assertTrue(str(exc), form)

    def test_990ez_core_answers_reach_the_screen(self):
        zero = "0"
        part1 = {k: zero for k in ("1", "2", "3", "4", "5a", "5b", "6a", "6b", "6c", "7a", "7b", "8",
                                   "10", "11", "12", "13", "14", "15", "16", "20")}
        part1.update({"1": "1000", "3": "500"})
        answers = {"part1": part1,
                   "beginning": {"22": "0", "23": "0", "24": "0", "26": "0"},
                   "end": {"22": "1500", "23": "0", "24": "0", "26": "0"}}
        self.ws.calculate("990ez", answers, reviewed=True)
        self.assertEqual(self.get("990ez", "9", 1), "1500.00")
        self.assertEqual(self.get("990ez", "21", 1), "1500.00")


if __name__ == "__main__":
    unittest.main()
