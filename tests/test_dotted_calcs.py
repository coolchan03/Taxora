"""Calculate-button adapters for dotted/column screens: 8995-A Schedules A and D, 8825 Schedule A,
1120-S Schedule D, and the full columns of Forms 1040-X and 1120-X."""
import unittest

from taxora import form_calcs, form_screens
from taxora.print_from_calc import entry_values

NEW = ("8995aa", "8995ad", "8825sa", "1120ssd")


def values(form, lines, *, page=1):
    return {form_screens.field_name(form, page, line): text for line, text in lines.items()}


class DottedEntryTests(unittest.TestCase):
    def test_every_new_entry_line_is_on_the_screen(self):
        for form in NEW + ("1040x", "1120x"):
            calc = form_calcs.CALCS[form]
            names = {f.line for s in form_screens.sections_for(form) for f in s.fields}
            self.assertEqual(set(calc.entry) - names, set(), form)

    def test_dotted_result_keys_map_to_screen_fields(self):
        applied, unmapped = entry_values("8995ad", {"2.A": "10000", "6.A": "900.00"})
        self.assertEqual(applied, {"8995ad:p1:2.A": "10000.00", "8995ad:p1:6.A": "900.00"})
        self.assertEqual(unmapped, [])
        applied, unmapped = entry_values("1120ssd", {"1a.h": "400.25", "7": "100.00"})
        self.assertEqual(applied, {"1120ssd:p1:1a.h": "400.25", "1120ssd:p1:7": "100.00"})
        self.assertEqual(unmapped, [])

    def test_nested_dotted_lines_and_page_of_work(self):
        applied, unmapped = entry_values("1120ssd", {"lines": {"8a.h": "200.00"}, "note": "x"})
        self.assertEqual(applied, {"1120ssd:p1:8a.h": "200.00"})
        self.assertEqual(unmapped, ["note"])


class Form1040XColumnTests(unittest.TestCase):
    INPUTS = {
        "1.A": "80000", "1.C": "90000", "2.A": "30000", "2.C": "30000",
        "4a.A": "0", "4a.C": "0", "4b.A": "0", "4b.C": "0",
        "6.A": "5700", "6.C": "7900", "7.A": "0", "7.C": "0",
        "10.A": "0", "10.C": "0", "12.A": "6000", "12.C": "6000",
        "13.A": "0", "13.C": "0", "14.A": "0", "14.C": "0", "15.A": "0", "15.C": "0",
        "16": "0", "18": "0", "22": "0", "23": "0",
    }

    def test_columns_a_b_c_and_derived_lines_reach_the_screen(self):
        result, page = form_calcs.run("1040x", values("1040x", self.INPUTS), {}, reviewed=True)
        self.assertEqual(page, 1)
        # 3 = 1 - 2; 5 = 3 - (4a + 4b); 8 = 6 - 7 floored at 0; 11 = 8 + 10.
        self.assertEqual((result["3.A"], result["3.B"], result["3.C"]), ("50000.00", "10000.00", "60000.00"))
        self.assertEqual((result["5.A"], result["5.C"]), ("50000.00", "60000.00"))
        self.assertEqual((result["8.A"], result["8.C"]), ("5700.00", "7900.00"))
        self.assertEqual((result["11.A"], result["11.C"]), ("5700.00", "7900.00"))
        self.assertEqual((result["6.B"], result["12.B"]), ("2200.00", "0.00"))
        applied, unmapped = entry_values("1040x", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(applied["1040x:p1:3.B"], "10000.00")
        self.assertEqual(applied["1040x:p1:5.C"], "60000.00")
        self.assertEqual(applied["1040x:p1:8.A"], "5700.00")
        self.assertEqual(applied["1040x:p1:11.C"], "7900.00")
        self.assertEqual(applied["1040x:p1:17"], "6000.00")
        self.assertEqual(applied["1040x:p1:20"], "1900.00")


class Form1120XColumnTests(unittest.TestCase):
    def test_columns_and_line_5d_reach_the_screen(self):
        original = {"1": "1000000", "2": "800000", "4": "42000", "5a": "0", "5b": "40000",
                    "5c": "0", "5e": "0", "5f": "0", "5g": "0"}
        corrected = dict(original, **{"1": "1100000", "4": "63000"})
        screen = {}
        for line in original:
            screen[f"{line}.a"] = original[line]
            screen[f"{line}.c"] = corrected[line]
        screen.update({"6": "2000", "8": "0", "12": "0", "12.credited": "0"})
        result, page = form_calcs.run("1120x", values("1120x", screen), {}, reviewed=True)
        self.assertEqual(page, 1)
        self.assertEqual((result["3.a"], result["3.b"], result["3.c"]), ("200000.00", "100000.00", "300000.00"))
        # 5d = 5a + 5b - 5c in each column.
        self.assertEqual((result["5d.a"], result["5d.b"], result["5d.c"]), ("40000.00", "0.00", "40000.00"))
        self.assertNotIn("line12", result)
        applied, unmapped = entry_values("1120x", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(applied["1120x:p1:5d.c"], "40000.00")
        self.assertEqual(applied["1120x:p1:3.b"], "100000.00")
        self.assertEqual(applied["1120x:p1:9"], "42000.00")
        self.assertEqual(applied["1120x:p1:10"], "21000.00")


class Form8995AATests(unittest.TestCase):
    def test_phase_in_columns_and_part_two(self):
        screen = values("8995aa", {"2.A": "100000", "3.A": "40000", "4.A": "10000",
                                   "5": "222300", "16.A": "10000", "16.B": "5000", "18": "222300"})
        result, page = form_calcs.run("8995aa", screen, {"filing_status": "single"}, reviewed=True)
        self.assertIsNone(page)
        self.assertEqual(result["6"], "197300.00")
        self.assertEqual(result["7"], "25000.00")
        self.assertEqual(result["8"], "50000.00")
        self.assertEqual(result["9"], "0.500000")
        self.assertEqual(result["10"], "0.500000")
        self.assertEqual((result["11.A"], result["12.A"], result["13.A"]), ("50000.00", "20000.00", "5000.00"))
        self.assertEqual(result["17"], "15000.00")
        self.assertEqual(result["19"], "197300.00")
        self.assertEqual(result["20"], "25000.00")
        self.assertEqual(result["21"], "50000.00")
        self.assertEqual(result["22"], "0.500000")
        self.assertEqual(result["23"], "0.500000")
        self.assertEqual(result["24"], "7500.00")
        applied, unmapped = entry_values("8995aa", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(applied["8995aa:p1:11.A"], "50000.00")
        self.assertEqual(applied["8995aa:p1:24"], "7500.00")
        self.assertEqual(applied["8995aa:p1:9"], "0.500000")

    def test_below_threshold_is_full_percentage_and_above_range_is_zero(self):
        low, _ = form_calcs.run("8995aa", values("8995aa", {"2.A": "10000", "5": "100000"}),
                                {"filing_status": "single"}, reviewed=True)
        self.assertEqual(low["9"], "0.000000")
        self.assertEqual(low["10"], "1.000000")
        self.assertEqual(low["11.A"], "10000.00")
        high, _ = form_calcs.run("8995aa", values("8995aa", {"2.A": "10000", "5": "300000"}),
                                 {"filing_status": "single"}, reviewed=True)
        self.assertEqual(high["10"], "0.000000")
        self.assertEqual(high["11.A"], "0.00")
        mfj, _ = form_calcs.run("8995aa", values("8995aa", {"5": "300000"}),
                                {"filing_status": "mfj"}, reviewed=True)
        self.assertEqual((mfj["6"], mfj["8"]), ("394600.00", "100000.00"))

    def test_typed_thresholds_need_no_filing_status_answer(self):
        result, _ = form_calcs.run("8995aa", values("8995aa", {"5": "222300", "6": "197300", "8": "50000"}),
                                   {}, reviewed=True)
        self.assertEqual(result["7"], "25000.00")
        self.assertEqual(result["10"], "0.500000")

    def test_missing_filing_status_and_threshold_refuses(self):
        with self.assertRaises(ValueError):
            form_calcs.run("8995aa", values("8995aa", {"5": "222300"}), {}, reviewed=True)
        with self.assertRaises(ValueError):
            form_calcs.run("8995aa", values("8995aa", {"18": "222300", "16.A": "1000"}), {}, reviewed=True)

    def test_blank_screen_returns_empty_result(self):
        self.assertEqual(form_calcs.run("8995aa", {}, {}, reviewed=True), ({}, None))


class Form8995ADTests(unittest.TestCase):
    def test_patron_reduction_per_column(self):
        result, _ = form_calcs.run("8995ad", values("8995ad", {
            "2.A": "10000", "4.A": "2000", "2.B": "10000", "4.B": "1000"}), {}, reviewed=True)
        self.assertEqual((result["3.A"], result["5.A"], result["6.A"]), ("900.00", "1000.00", "900.00"))
        self.assertEqual((result["3.B"], result["5.B"], result["6.B"]), ("900.00", "500.00", "500.00"))
        self.assertNotIn("6.C", result)
        applied, unmapped = entry_values("8995ad", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(applied["8995ad:p1:6.B"], "500.00")

    def test_negative_patron_amounts_refused(self):
        with self.assertRaises(ValueError):
            form_calcs.run("8995ad", values("8995ad", {"2.A": "-1", "4.A": "0"}), {}, reviewed=True)
        with self.assertRaises(ValueError):
            form_calcs.run("8995ad", values("8995ad", {"2.A": "0", "4.A": "-1"}), {}, reviewed=True)


class Form8825SATests(unittest.TestCase):
    def test_line_31_totals_each_column(self):
        result, _ = form_calcs.run("8825sa", values("8825sa", {
            "1.A": "100", "2.A": "200.50", "30.A": "50", "1.B": "75", "20.C": "10", "12.D": "0"}), {}, reviewed=True)
        self.assertEqual(result["31.A"], "350.50")
        self.assertEqual(result["31.B"], "75.00")
        self.assertEqual(result["31.C"], "10.00")
        self.assertEqual(result["31.D"], "0.00")
        applied, unmapped = entry_values("8825sa", result)
        self.assertEqual(unmapped, [])
        self.assertEqual(applied["8825sa:p1:31.A"], "350.50")
        self.assertEqual(form_calcs.run("8825sa", {}, {}, reviewed=True), ({}, None))


class Form1120SSDTests(unittest.TestCase):
    def screen(self):
        first = values("1120ssd", {"1a.d": "1000", "1a.e": "600", "4": "100",
                                   "1b.g": "50", "1b.d": "500", "1b.e": "400",
                                   "8a.d": "500", "8a.e": "300", "11": "25"})
        second = values("1120ssd", {"16": "100000", "17": "80000", "19": "0", "22": "0"}, page=2)
        return {**first, **second}

    def test_box_totals_and_built_in_gains(self):
        result, page = form_calcs.run("1120ssd", self.screen(), {"schedule_b_line8": "90000"}, reviewed=True)
        self.assertIsNone(page)
        self.assertEqual(result["1a.h"], "400.00")
        self.assertEqual(result["1b.h"], "150.00")
        self.assertEqual(result["8a.h"], "200.00")
        self.assertEqual(result["7"], "650.00")       # 400 + 150 + 100
        self.assertEqual(result["15"], "225.00")      # 200 + 25
        self.assertEqual(result["18"], "80000.00")
        self.assertEqual(result["20"], "80000.00")
        self.assertEqual(result["21"], "16800.00")
        self.assertEqual(result["22"], "0.00")
        self.assertEqual(result["23"], "16800.00")
        applied, unmapped = entry_values("1120ssd", result, page=None)
        self.assertEqual(unmapped, [])
        self.assertEqual(applied["1120ssd:p1:1b.h"], "150.00")
        self.assertEqual(applied["1120ssd:p2:23"], "16800.00")

    def test_part_three_needs_schedule_b_line_8(self):
        screen = values("1120ssd", {"16": "100000", "17": "80000", "19": "0", "22": "0"}, page=2)
        with self.assertRaises(ValueError) as caught:
            form_calcs.run("1120ssd", screen, {}, reviewed=True)
        self.assertIn("Schedule B line 8", str(caught.exception))

    def test_part_one_and_two_without_part_three(self):
        result, _ = form_calcs.run("1120ssd", values("1120ssd", {"8a.d": "500", "8a.e": "300"}), {}, reviewed=True)
        self.assertEqual(result, {"8a.h": "200.00", "15": "200.00"})
        self.assertEqual(form_calcs.run("1120ssd", {}, {}, reviewed=True), ({}, None))


if __name__ == "__main__":
    unittest.main()
