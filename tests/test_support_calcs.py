"""Calculate-button adapters for supporting 2025 forms (Form 5329, 8859, 6781, 1040-X, 1120-X)."""
import unittest

from taxora import form_calcs, form_screens
from taxora.print_from_calc import entry_values

NEW = ("5329", "8859", "6781", "1040x", "1120x")


def values(form, lines, *, page=1):
    return {form_screens.field_name(form, page, line): text for line, text in lines.items()}


class SupportCalcScreenTests(unittest.TestCase):
    def test_every_new_entry_line_is_on_the_screen(self):
        for form in NEW:
            calc = form_calcs.CALCS[form]
            names = {f.line for s in form_screens.sections_for(form) for f in s.fields}
            self.assertEqual(set(calc.entry) - names, set(), form)

    def test_5329_part1_and_part3(self):
        screen = values("5329", {"1": "10000", "2": "2000", "9": "1000", "10": "200",
                                 "11": "100", "12": "100", "15": "50"})
        result, page = form_calcs.run("5329", screen, {"ira_value": "9000"}, reviewed=True)
        self.assertIsNone(page)
        self.assertEqual(result["lines"]["3"], "8000.00")
        self.assertEqual(result["lines"]["4"], "800.00")
        self.assertEqual(result["lines"]["13"], "400.00")
        self.assertEqual(result["lines"]["14"], "600.00")
        self.assertEqual(result["lines"]["16"], "650.00")
        self.assertEqual(result["lines"]["17"], "39.00")
        applied, unmapped = entry_values("5329", result)
        self.assertEqual(applied["5329:p1:3"], "8000.00")
        self.assertEqual(applied["5329:p1:17"], "39.00")

    def test_5329_part3_needs_the_year_end_value(self):
        screen = values("5329", {"9": "1000", "10": "0", "11": "0", "12": "0", "15": "100"})
        with self.assertRaises(ValueError) as caught:
            form_calcs.run("5329", screen, {}, reviewed=True)
        self.assertIn("ira_value", str(caught.exception))

    def test_5329_part9_and_blank_screen(self):
        screen = values("5329", {"52a": "5000", "53a": "2000", "52b": "1000", "53b": "1500"}, page=3)
        result, _ = form_calcs.run("5329", screen, {}, reviewed=True)
        self.assertEqual(result["lines"], {"54a": "300.00", "54b": "0.00", "55": "300.00"})
        blank, _ = form_calcs.run("5329", {}, {}, reviewed=True)
        self.assertEqual(blank, {"lines": {}})

    def test_8859_maps_lines_2_to_4(self):
        result, _ = form_calcs.run("8859", values("8859", {"1": "3000"}),
                                   {"tax_before_credits": "5000", "other_credits_total": "1500"},
                                   reviewed=True)
        applied, _ = entry_values("8859", result)
        self.assertEqual(applied["8859:p1:2"], "3500.00")
        self.assertEqual(applied["8859:p1:3"], "3000.00")
        self.assertEqual(applied["8859:p1:4"], "0.00")
        self.assertEqual(result["schedule3_line6h"], result["line3"])

    def test_8859_blank_line_1_refuses(self):
        with self.assertRaises(ValueError):
            form_calcs.run("8859", {}, {"tax_before_credits": "5000"}, reviewed=True)

    def test_6781_part1_and_part2_stays_manual(self):
        screen = values("6781", {"2.b": "2000", "2.c": "12000", "4": "0"})
        result, _ = form_calcs.run("6781", screen, {"box_d": "no"}, reviewed=True)
        applied, _ = entry_values("6781", result)
        self.assertEqual(applied["6781:p1:3"], "10000.00")
        self.assertEqual(applied["6781:p1:7"], "10000.00")
        self.assertEqual(applied["6781:p1:8"], "4000.00")
        self.assertEqual(applied["6781:p1:9"], "6000.00")
        self.assertNotIn("line11a", result)
        self.assertNotIn("line13b", result)

    def test_6781_box_d_carryback(self):
        screen = values("6781", {"2.b": "9000", "2.c": "1000", "6": "8000"})
        result, _ = form_calcs.run("6781", screen, {"box_d": "yes"}, reviewed=True)
        self.assertEqual(str(result["line5"]), "-8000.00")
        self.assertEqual(str(result["line7"]), "0.00")
        with self.assertRaises(ValueError):
            form_calcs.run("6781", values("6781", {"2.b": "9000", "2.c": "1000", "6": "8001"}),
                           {"box_d": "yes"}, reviewed=True)

    def test_1040x_figures_the_bottom_totals(self):
        screen = values("1040x", {
            "1.A": "80000", "1.C": "90000", "2.A": "30000", "2.C": "30000",
            "4a.A": "0", "4a.C": "0", "4b.A": "0", "4b.C": "0",
            "6.A": "5700", "6.C": "7900", "7.A": "0", "7.C": "0",
            "10.A": "0", "10.C": "0", "12.A": "6000", "12.C": "6000",
            "13.A": "0", "13.C": "0", "14.A": "0", "14.C": "0", "15.A": "0", "15.C": "0",
            "16": "0", "18": "0", "22": "0", "23": "0"})
        result, _ = form_calcs.run("1040x", screen, {}, reviewed=True)
        applied, _ = entry_values("1040x", result)
        self.assertEqual(applied["1040x:p1:17"], "6000.00")
        self.assertEqual(applied["1040x:p1:19"], "6000.00")
        self.assertEqual(applied["1040x:p1:20"], "1900.00")
        self.assertEqual(str(result["line21"]), "0.00")

    def test_1120x_figures_lines_7_to_11_and_keeps_the_line_12_split(self):
        original = {"1": "1000000", "2": "800000", "4": "42000", "5a": "0", "5b": "40000",
                    "5c": "0", "5e": "0", "5f": "0", "5g": "0"}
        corrected = dict(original, **{"1": "1100000", "4": "63000"})
        screen = {}
        for line in original:
            screen[f"{line}.a"] = original[line]
            screen[f"{line}.c"] = corrected[line]
        screen.update({"6": "2000", "8": "0", "12": "0", "12.credited": "0"})
        result, _ = form_calcs.run("1120x", values("1120x", screen), {}, reviewed=True)
        applied, _ = entry_values("1120x", result)
        self.assertEqual(applied["1120x:p1:7"], "42000.00")
        self.assertEqual(applied["1120x:p1:9"], "42000.00")
        self.assertEqual(applied["1120x:p1:10"], "21000.00")
        self.assertEqual(applied["1120x:p1:11"], "0.00")
        self.assertNotIn("line12", result)

    def test_blank_entries_either_refuse_or_return_a_result(self):
        for form in NEW:
            try:
                result, _ = form_calcs.run(form, {}, {}, reviewed=True)
            except ValueError as exc:
                self.assertTrue(str(exc), form)
            else:
                self.assertIsInstance(result, dict, form)


if __name__ == "__main__":
    unittest.main()
