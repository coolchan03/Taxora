"""Schedule M-3 (Form 1065) joined to the Form 1065 return (synthetic, hand-checked).

Part II line 26 column (a) = Part I line 11 and column (d) = Analysis line 1; Schedule M-1 is left out with
Parts II and III, or kept with line 1 = Part I line 11 under $50 million of total assets (Instructions for
Schedule M-3 (Form 1065), Rev. 11/2023).
"""
import unittest

from taxora.form1065_m3_part23 import PART2_INPUT_ROWS, PART3_INPUT_ROWS
from taxora.form1065_return import build
from taxora.individual_payroll import WorkpaperError
from test_form1065_return import return_input

Z = {c: "0" for c in "abcd"}


def part1(line11="81000"):
    return {"line4a_worldwide_income": line11, "line5a_foreign_entity_income": "0",
            "line5b_foreign_entity_loss": "0", "line6a_us_entity_income": "0", "line6b_us_entity_loss": "0",
            "line7a_other_foreign_disregarded_income_loss": "0", "line7b_other_us_disregarded_income_loss": "0",
            "line8_consolidation_adjustments": "0", "line9_period_adjustment": "0",
            "line10_other_adjustments": "0", "reported_line11": line11}


def parts23(expense_d="9000"):
    p2 = {k: dict(Z) for k in PART2_INPUT_ROWS}
    p2["25"] = {"a": "90000", "b": "0", "c": "0", "d": "90000"}
    p3 = {k: dict(Z) for k in PART3_INPUT_ROWS}
    p3["30"] = {"a": "9000", "b": "0", "c": str(int(expense_d) - 9000), "d": expense_d}
    return p2, p3


class InTheReturn(unittest.TestCase):
    def test_parts_2_and_3_replace_schedule_m1(self):
        q = return_input()
        del q["schedule_m1"]
        p2, p3 = parts23()
        q["schedule_m3"] = {"part1": part1(), "part2": p2, "part3": p3}
        r = build(q)
        self.assertEqual(str(r["forms"]["schedule_m3"]["part2"]["26"]["d"]), "81000.00")
        self.assertNotIn("Schedule M-1", " ".join(r["open_parts"]))

    def test_tax_year_2024(self):
        # Schedule M-3 (Form 1065) Rev. December 2021 and its Rev. November 2023 instructions serve 2024 too.
        q = return_input()
        del q["schedule_m1"]
        p2, p3 = parts23()
        q["schedule_m3"] = {"part1": part1(), "part2": p2, "part3": p3}
        m3 = build(q, tax_year=2024)["forms"]["schedule_m3"]
        self.assertEqual(str(m3["part2"]["26"]["d"]), "81000.00")
        self.assertEqual(m3["tax_year"], 2024)

    def test_column_d_must_tie_to_the_analysis(self):
        q = return_input()
        del q["schedule_m1"]
        p2, p3 = parts23("9100")
        q["schedule_m3"] = {"part1": part1(), "part2": p2, "part3": p3}
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_part1_with_schedule_m1(self):
        q = return_input()
        q["schedule_m3"] = {"part1": part1()}
        self.assertIsNone(build(q)["forms"]["schedule_m3"]["part2"])
        q["schedule_m3"] = {"part1": part1("80000")}
        with self.assertRaises(WorkpaperError):
            build(q)


if __name__ == "__main__":
    unittest.main()
