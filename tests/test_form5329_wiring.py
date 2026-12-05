"""Form 5329 totals wired to Schedule 2 line 8 and Form 1040 line 23 (2025). Synthetic values only."""
import unittest

from taxora.form5329 import part1, part3, part9, schedule2_line8
from taxora.individual_schedules_2_3 import schedule2, ScheduleError
from taxora.form1040_chain import chain, ChainError


def _base_1040(**over):
    v = {"1z": "100000.00", "2b": "1000.00", "3b": "500.00", "4b": "0", "5b": "0",
         "6b": "0", "7a": "2000.00", "8": "0", "10": "3000.00", "12e": "15750.00",
         "13a": "0", "13b": "0", "16": "10000.00", "17": "0", "19": "0", "20": "0",
         "23": "0", "25d": "12000.00", "26": "0", "27a": "0", "28": "0", "29": "0",
         "30": "0", "31": "0"}
    v.update(over)
    return v


class Schedule2Line8Tests(unittest.TestCase):
    def test_line8_sums_printed_tax_lines_of_parts_computed(self):
        # Part I line 4 = 10% of 8000.00 = 800.00; Part III line 17 = 6% of 900.00 = 54.00
        merged = {**part1({"1": "10000.00", "2": "2000.00"}),
                  **part3({"9": "1000.00", "10": "100.00", "11": "200.00", "12": "100.00",
                            "15": "300.00", "ira_value": "5000.00"})}
        self.assertEqual(schedule2_line8(merged), "854.00")

    def test_part_ix_line55_included(self):
        merged = part9({"52a": "5000.00", "53a": "3000.00", "52b": "2000.00", "53b": "500.00"})
        self.assertEqual(schedule2_line8(merged), "575.00")

    def test_non_tax_lines_are_not_added(self):
        # Line 3 (base for line 4) and line 13 (subtotal) must not be counted
        self.assertEqual(schedule2_line8({"3": "8000.00", "13": "400.00", "16": "900.00"}), "0.00")

    def test_no_parts_is_zero(self):
        self.assertEqual(schedule2_line8({}), "0.00")


class Schedule2WiringTests(unittest.TestCase):
    def setUp(self):
        self.merged = {**part1({"1": "10000.00", "2": "2000.00"}),
                       **part3({"9": "1000.00", "10": "100.00", "11": "200.00", "12": "100.00",
                                 "15": "300.00", "ira_value": "5000.00"})}

    def test_schedule2_line8_comes_from_form5329(self):
        r = schedule2({"1a": "100.00"}, form5329=self.merged)
        self.assertEqual(r["8"], "854.00")
        self.assertEqual(r["21"], "854.00")

    def test_line8_also_entered_as_leaf_is_refused(self):
        with self.assertRaises(ScheduleError):
            schedule2({"8": "1.00"}, form5329=self.merged)

    def test_no_form5329_leaves_line8_as_entered(self):
        self.assertEqual(schedule2({"8": "200.00"})["21"], "200.00")


class Form1040WiringTests(unittest.TestCase):
    def test_line23_is_schedule2_line21_and_flows_to_total_tax(self):
        s2 = schedule2({}, form5329={**part1({"1": "10000.00", "2": "2000.00"})})
        self.assertEqual(s2["21"], "800.00")
        base = _base_1040()
        del base["23"]
        r = chain(base, schedule2=s2)
        # 22 = 18 - 21 = 10000.00; 24 = 22 + 23 = 10800.00
        self.assertEqual(r["24"], "10800.00")

    def test_line23_also_entered_is_refused(self):
        s2 = schedule2({}, form5329={})
        with self.assertRaises(ChainError):
            chain(_base_1040(**{"23": "5.00"}), schedule2=s2)

    def test_line23_without_schedule2_still_required(self):
        base = _base_1040()
        del base["23"]
        with self.assertRaises(ChainError):
            chain(base)

    def test_schedule2_without_line21_refused(self):
        base = _base_1040()
        del base["23"]
        with self.assertRaises(ChainError):
            chain(base, schedule2={})


if __name__ == "__main__":
    unittest.main()
