"""Form 8990 (2025) limit on Form 1120 line 18, Form 1125-E on line 12, and the figured line 29a.

Sources: f8990--2025.pdf and i8990--122025.pdf (line 6 tentative taxable income "computed as though
all of the business interest expense is otherwise allowable"; lines 8, 9, 11, 18, 22, 26, 29-31;
30% of ATI; $31 million gross receipts test); f1125e.pdf (Rev. 10-2016) and its instructions
(Rev. 10-2018) lines 2-4 to Form 1120 line 12; i1120--2025.pdf line 29a and line 30. Synthetic
amounts only.
"""
import unittest
from decimal import Decimal as D

from taxora.form1120_return import ReturnError, build
from tests.test_form1120_return import tiny, without_schedules

FULL = dict(gross_receipts="200000", returns_allowances="0", cost_of_goods_sold="0", payments="0",
            nol_deduction="0", special_deductions="0", dividends="0", interest="1000",
            gross_rents="0", gross_royalties="0", capital_gain_net_income="0", gain_4797="0",
            other_income="0", officer_compensation="0", charitable_contributions="0",
            salaries="100000", repairs="0", bad_debts="0", rents="0", taxes_licenses="0",
            depreciation="20000", depletion="0", advertising="0", pension_plans="0",
            employee_benefits="0", energy_efficient_buildings="0", other_deductions="0")


def form8990(avg="40000000"):
    return {"current_business_interest": "60000", "floor_plan_interest": "0",
            "carryforward_from_2024": "5000", "business_interest_income": "1000",
            "excepted_interest_expense": "0", "avg_gross_receipts": avg, "tax_shelter": False,
            "adjustments": {}}


def ret(page=None, **extra):
    q = without_schedules(tiny())
    q["page1"] = dict(FULL, **(page or {}))
    q.update(extra)
    return q


class Form8990OnLine18(unittest.TestCase):
    def test_large_corporation_is_limited_to_30_percent_of_ati(self):
        # Line 6 page: 201,000 - (100,000 + 20,000 + 60,000) = 21,000. ATI = 21,000 + line 8 60,000
        # + line 11 20,000 - line 18 1,000 = 100,000; 30% = 30,000; line 29 = 31,000; line 5 =
        # 65,000 -> line 30 31,000, line 31 34,000 to 2026. Line 28 = 201,000 - 151,000 = 50,000.
        out = build(ret(form_8990=form8990()))
        lines = out["form_8990"]["lines"]
        self.assertEqual((lines["6"], lines["11"], lines["22"], lines["26"], lines["29"], lines["30"]),
                         ("21000.00", "20000.00", "100000.00", "30000.00", "31000.00", "31000.00"))
        self.assertEqual(out["form_8990"]["carryforward_to_2026"], D("34000.00"))
        self.assertEqual((out["page1"]["18"], out["page1"]["28"], out["page1"]["31"]),
                         (D("31000.00"), D("50000.00"), D("10500.00")))

    def test_small_business_deducts_all_interest_and_the_carryforward(self):
        out = build(ret(form_8990=form8990(avg="10000000")))
        self.assertTrue(out["form_8990"]["small_business"])
        self.assertEqual((out["page1"]["18"], out["page1"]["28"]), (D("65000.00"), D("16000.00")))
        self.assertEqual(out["form_8990"]["carryforward_to_2026"], D("0.00"))

    def test_nol_in_line_6_is_added_back_on_line_9(self):
        # Line 6 page: line 28 21,000, NOL 80% = 16,800, line 6 4,200, line 9 16,800: same ATI.
        # Final page: line 28 50,000, NOL 40,000, line 30 10,000, carryover 60,000 to 2026.
        out = build(ret({"nol_deduction": None, "pre2018_nol_carryover": "0",
                         "post2017_nol_carryover": "100000"}, form_8990=form8990()))
        lines = out["form_8990"]["lines"]
        self.assertEqual((lines["6"], lines["9"], lines["22"], lines["30"]),
                         ("4200.00", "16800.00", "100000.00", "31000.00"))
        self.assertEqual((out["page1"]["29a"], out["page1"]["30"]), (D("40000.00"), D("10000.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ReturnError, "don't enter interest_expense"):
            build(ret({"interest_expense": "1"}, form_8990=form8990()))
        bad = form8990()
        bad["adjustments"] = {"8": "60000"}
        with self.assertRaisesRegex(ReturnError, "figured from page 1"):
            build(ret(form_8990=bad))
        bad["adjustments"] = {"12": "1"}
        with self.assertRaisesRegex(ReturnError, "pass-through"):
            build(ret(form_8990=bad))


class Form1125EOnLine12(unittest.TestCase):
    def test_officer_pay_less_amounts_claimed_elsewhere(self):
        # Line 2 = 70,000 + 30,000 = 100,000; line 3 10,000 in cost of goods sold; line 4 = 90,000.
        page = dict(FULL, interest_expense="0")
        del page["officer_compensation"]
        officers = {"officers": [
            {"name": "Officer One", "ssn": "0001", "percent_time": "100", "percent_common": "60",
             "percent_preferred": "0", "compensation": "70000"},
            {"name": "Officer Two", "ssn": "0002", "percent_time": "50", "percent_common": "40",
             "percent_preferred": "0", "compensation": "30000"}], "claimed_elsewhere": "10000"}
        q = ret(page)
        q["page1"] = page
        q["sources"] = {"form_1125e": officers}
        out = build(q)
        detail = out["sources"]["form_1125e"]
        self.assertEqual((detail["2"], detail["4"], out["page1"]["12"]),
                         (D("100000.00"), D("90000.00"), D("90000.00")))
        self.assertFalse(detail["required"])  # total receipts 201,000 < 500,000

    def test_entered_nol_is_refigured_on_the_line_6_page(self):
        # Line 29a entered as 40,000 (no vintages): on the line 6 page it is treated as a post-2017
        # carryover, so line 9 = 16,800 (80% of 21,000) as above; the final page keeps 40,000.
        out = build(ret({"nol_deduction": "40000"}, form_8990=form8990()))
        self.assertEqual((out["form_8990"]["lines"]["9"], out["page1"]["29a"], out["page1"]["30"]),
                         ("16800.00", D("40000.00"), D("10000.00")))

    def test_bad_rows(self):
        from taxora.form1125e import Form1125EError, compute
        row = {"name": "A", "ssn": "1", "percent_time": "101", "percent_common": "0",
               "percent_preferred": "0", "compensation": "1"}
        with self.assertRaisesRegex(Form1125EError, "column \\(c\\)"):
            compute({"officers": [row], "claimed_elsewhere": "0"})
        row["percent_time"] = "NaN"
        with self.assertRaises(Form1125EError):
            compute({"officers": [row], "claimed_elsewhere": "0"})
        row["percent_time"] = "100"
        with self.assertRaisesRegex(Form1125EError, "line 3"):
            compute({"officers": [row], "claimed_elsewhere": "2"})


if __name__ == "__main__":
    unittest.main()
