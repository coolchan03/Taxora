"""Screen adapters for Schedule R (Form 1040) and Form 1040-ES (2025)."""
import unittest

from taxora import form_calcs, form_screens
from taxora.print_from_calc import entry_values


def values(form, lines, *, page=1):
    return {form_screens.field_name(form, page, line): text for line, text in lines.items()}


class ExtraCalcScreenTests(unittest.TestCase):
    def test_every_entry_line_is_on_the_screen(self):
        for form in ("1040sr", "1040es"):
            calc = form_calcs.CALCS[form]
            names = {f.line for s in form_screens.sections_for(form) for f in s.fields}
            self.assertEqual(set(calc.entry) - names, set(), form)

    def test_schedule_r_ticked_box_and_lines(self):
        screen = values("1040sr", {"cb1": "X"}, page=1)
        screen.update(values("1040sr", {"13a": "0", "13b": "0", "14": "8000", "21": "1500"}, page=2))
        result, page = form_calcs.run("1040sr", screen, {}, reviewed=True)
        self.assertIsNone(page)
        # line 16 = 8000 - 7500 = 500; line 17 = 250; line 19 = 5000 - 250 = 4750; 15% = 712.50.
        self.assertEqual(result["line22"], "712.50")
        applied, _ = entry_values("1040sr", result)
        self.assertEqual(applied["1040sr:p2:22"], "712.50")
        self.assertEqual(result["schedule3_line6d"], "712.50")

    def test_schedule_r_box_answer_and_cap(self):
        screen = values("1040sr", {"14": "12000", "21": "500"}, page=2)
        result, _ = form_calcs.run("1040sr", screen, {"part1_box": "3"}, reviewed=True)
        self.assertEqual(result["line20"], "975.00")
        self.assertEqual(result["line22"], "500.00")

    def test_schedule_r_needs_one_box(self):
        screen = values("1040sr", {"14": "10000", "21": "500"}, page=2)
        with self.assertRaises(ValueError):
            form_calcs.run("1040sr", screen, {}, reviewed=True)
        screen = values("1040sr", {"cb1": "X", "cb2": "X"}, page=1)
        with self.assertRaises(ValueError):
            form_calcs.run("1040sr", screen, {}, reviewed=True)

    def test_1040es_basic_worksheet(self):
        screen = values("1040es", {"1": "80000", "2a": "15000", "2b": "0", "5": "0", "7": "0",
                                   "9": "0", "10": "0", "11b": "0", "13": "0"}, page=8)
        result, page = form_calcs.run("1040es", screen, {"filing_status": "single"}, reviewed=True)
        self.assertEqual(page, 8)
        self.assertEqual(result["3"], "65000.00")
        self.assertGreater(float(result["4"]), 0)
        applied, _ = entry_values("1040es", result, page=8)
        self.assertEqual(applied["1040es:p8:3"], "65000.00")
        self.assertEqual(applied["1040es:p8:15"], result["15"])

    def test_1040es_preferential_income_needs_reviewed_tax(self):
        screen = values("1040es", {"1": "80000", "2a": "15000", "2b": "0"}, page=8)
        with self.assertRaises(ValueError):
            form_calcs.run("1040es", screen, {"filing_status": "single", "has_preferential_income": "yes"}, reviewed=True)
        result, _ = form_calcs.run("1040es", screen,
                                   {"filing_status": "single", "has_preferential_income": "yes", "line4_tax": "8000"},
                                   reviewed=True)
        self.assertEqual(result["4"], "8000.00")

    def test_1040es_prior_year_safe_harbor(self):
        screen = values("1040es", {"1": "100000", "2a": "0", "2b": "0", "13": "5"}, page=8)
        answers = {"filing_status": "mfj", "prior_year_tax": "10000", "prior_year_agi": "200000"}
        result, _ = form_calcs.run("1040es", screen, answers, reviewed=True)
        self.assertEqual(result["12b"], "11000.00")
        self.assertEqual(result["12c"], min(result["12a"], result["12b"]).__format__("s"))


if __name__ == "__main__":
    unittest.main()
