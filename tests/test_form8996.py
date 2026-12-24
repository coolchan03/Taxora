"""Form 8996 (Rev. 12-2021) investment standard and penalty (synthetic; Example 6 of the Rev. 12-2024
instructions for the 0.895 -> 0.90 rounding)."""
from decimal import Decimal as D
import unittest

from taxora.form8996 import calculate
from taxora.individual_payroll import WorkpaperError

PART5 = [{"qoz": "12345678901", "b": "89500.00", "c": "0.00", "d": "80000.00", "e": "0.00"}]


class Form8996(unittest.TestCase):
    def test_met(self):
        r = calculate(part5=[dict(PART5[0], d="95000.00")], part6=[], line8_total_assets_6m="100000",
                      line11_total_assets_ye="100000")
        self.assertEqual((r["lines"]["9"], r["lines"]["12"], r["lines"]["14"]), (D("0.90"), D("0.95"), D("0.93")))
        self.assertEqual(r["lines"]["15"], D("0.00"))

    def test_penalty(self):
        # 0.90 and 0.80 average 0.85. Nine months (April to December) at 100,000 assets, 80,000 QOZ property,
        # 7%: 90,000 - 80,000 = 10,000; x 7% = 700.00; / 12 = 58.333 -> 58.34; x 9 = 525.06.
        months = [{"total_assets": "100000", "qoz_property": "80000", "rate": "7"}] * 9
        r = calculate(part5=PART5, part6=[], line8_total_assets_6m="100000", line11_total_assets_ye="100000",
                      months=months)
        self.assertEqual(r["lines"]["14"], D("0.85"))
        self.assertEqual(r["part4"][0]["7"], D("58.34"))
        self.assertEqual(r["lines"]["15"], D("525.06"))

    def test_first_year_without_six_month_test(self):
        r = calculate(part5=[dict(PART5[0], b="0.00", d="92000.00")], part6=[], line8_total_assets_6m=None,
                      line11_total_assets_ye="100000", six_month_test_applies=False)
        self.assertEqual((r["lines"]["9"], r["lines"]["14"], r["lines"]["15"]), (D("0.00"), D("0.92"), D("0.00")))

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):   # below 0.90 without Part IV months
            calculate(part5=PART5, part6=[], line8_total_assets_6m="100000", line11_total_assets_ye="100000")
        with self.assertRaises(WorkpaperError):
            calculate(part5=PART5, part6=[{"qoz": "1", "ein": "00-0000001", "c": "-1", "f": "0"}],
                      line8_total_assets_6m="100000", line11_total_assets_ye="100000")


if __name__ == "__main__":
    unittest.main()


class InTheReturn(unittest.TestCase):
    def test_question_15_ties_to_line_15(self):
        from test_form1120s_return import ats5, rebuild, schedule_b_no
        q = ats5()
        q["schedule_b"] = schedule_b_no(**{"1": {"other": "Hybrid"}, "2a": "Construction", "2b": "Pyrotechnics",
                                           "15": "0.00"})
        q["form_8996"] = {"part5": [dict(PART5[0], d="95000.00")], "part6": [],
                          "line8_total_assets_6m": "100000", "line11_total_assets_ye": "100000"}
        r = rebuild(q)
        self.assertTrue(r["form_8996"]["met_90_percent"])
        self.assertFalse(any("Form 8996" in i for i in r["open_items"]))
        q["schedule_b"]["15"] = "10.00"
        with self.assertRaises(WorkpaperError):
            rebuild(q)


class InTheForm1065Return(unittest.TestCase):
    def test_question_25_ties_to_line_15(self):
        from taxora.form1065_return import build
        from test_form1065_return import return_input
        q = return_input()
        q["schedule_b"]["answers"].update({"25": True, "25_amount": "0.00"})
        q["form_8996"] = {"part5": [dict(PART5[0], d="95000.00")], "part6": [],
                          "line8_total_assets_6m": "100000", "line11_total_assets_ye": "100000"}
        self.assertTrue(build(q)["forms"]["form_8996"]["met_90_percent"])
        # Form 8996 (Rev. 12-2021) and its Rev. 12-2024 instructions serve tax year 2024 too, and the 2024
        # Form 1065 Schedule B question 25 asks the same thing.
        self.assertTrue(build(q, tax_year=2024)["forms"]["form_8996"]["met_90_percent"])
        q["schedule_b"]["answers"]["25_amount"] = "5.00"
        with self.assertRaises(WorkpaperError):
            build(q)

