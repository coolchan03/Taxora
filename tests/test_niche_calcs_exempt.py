import unittest
from decimal import Decimal

from taxora import form_screens, niche_calcs_exempt as nc, print_from_calc
from taxora.form990t import schedule_a

FORMS = {
    "990": nc.form990_adapter,
    "990ezb": nc.form990ezb_adapter,
    "990pf": nc.form990pf_adapter,
    "990sa": nc.form990sa_adapter,
    "990sc": nc.form990sc_adapter,
    "990sd": nc.form990sd_adapter,
    "990se": nc.form990se_adapter,
    "990sf": nc.form990sf_adapter,
    "990sg": nc.form990sg_adapter,
    "990sh": nc.form990sh_adapter,
    "990si": nc.form990si_adapter,
    "990sj": nc.form990sj_adapter,
    "990sk": nc.form990sk_adapter,
    "990sl": nc.form990sl_adapter,
    "990sm": nc.form990sm_adapter,
    "990sn": nc.form990sn_adapter,
    "990so": nc.form990so_adapter,
    "990t": nc.form990t_adapter,
    "990tsa": nc.form990tsa_adapter,
    "4720": nc.form4720_adapter,
    "5227": nc.form5227_adapter,
}


def _success_cases():
    zero5 = ["0"] * 5
    part2 = {"1": ["1000", "0", "0", "0", "0"], "2": zero5, "3": zero5,
             "8": zero5, "9": zero5, "10": ["500", "0", "0", "0", "0"]}
    school = ["1", "2", "3", "4a", "4b", "4c", "4d", "5a", "5b", "5c", "5d",
              "5e", "5f", "5g", "5h", "6a", "6b", "7"]
    columns = {c: {"line" + str(i): "0" for i in range(1, 10)} for c in "abc"}
    schedule = schedule_a(part1={"1a": "10000"})
    return {
        "990": ({}, {"revenue": {"1a": "1000"}, "expenses": {}, "beginning": {},
                     "end": {"1": "1000", "29": "1000"},
                     "net_assets_style": "other", "all_columns": False}),
        "990ezb": ({}, {"organization": "501c3", "contributions": [
            {"contributor": "A", "amount": "6000", "noncash": False}]}),
        "990pf": ({}, {"part5": {"kind": "domestic", "line27b": "100000", "line2": "0",
                                 "line4": "0", "line8": "0",
                                 "credits": {k: "0" for k in ("6a", "6b", "6c", "6d")}}}),
        "990sa": ({}, {"part2": {"entries": part2, "donors": [], "first_five_years": True}}),
        "990sc": ({}, {"limits": {"line1a": "100", "line1b": "0", "line1d": "0",
                                  "form4720_filed_4911": True}}),
        "990sd": ({}, {"part11": {"line1": "1000",
                                  "lines2": {"a": "100", "b": "0", "c": "0", "d": "0"},
                                  "lines4": {"a": "0", "b": "0"},
                                  "form990_part1_line12": "900"}}),
        "990se": ({}, {"answers": {k: True for k in school},
                       "explanations": {"3": "x", "5h": "x", "6b": "x"}}),
        "990sf": ({}, {"part4": {"answers": {k: False for k in "123456"}}}),
        "990sg": ({}, {"part2": {"columns": columns}}),
        "990sh": ({}, {"part3_line7": {"line5_medicare_revenue": "100",
                                       "line6_allowable_costs": "40"}}),
        "990si": ({}, {"part3": {"rows": [{"cash": "6000", "noncash": "0"}],
                                 "form990_part9_line2_a": "10000"}}),
        "990sj": ({}, {"part1_and_3": {"answers": {"1a": [], "3": [], "4a": False,
                                                   "4b": False, "4c": False},
                                       "section_501c3_c4_c29": False}}),
        "990sk": ({}, {"part3": {"issues": [{"4": "10", "5": "20", "8a": False}]}}),
        "990sl": ({}, {"schedule_l": {"section_4958_tax": "100", "tax_reimbursed": "20",
                                      "loans": [], "form_990ez": True}}),
        "990sm": ({}, {"rows": {"1": {"checked": True, "count": 1, "amount": "500",
                                      "method": "cost", "other": ""}},
                       "part8_line_1g": "500", "line29": 1, "line30a": False,
                       "line30b_described": None, "line31": False, "line32a": False,
                       "line32b_described": None, "line33_described": None}),
        "990sn": ({}, {"part4_line31": False, "part4_line32": False, "part1": None,
                       "part2": None, "distributed_all_assets": None,
                       "part10_eoy_total_assets": None,
                       "part10_eoy_total_liabilities": None}),
        "990so": ({}, {"entries": {"Part VI line 2": "Reviewed process."}}),
        "990t": ({}, {"entity": "corporation", "schedules": [schedule]}),
        "990tsa": ({}, {"part1": {"1a": "1000"}}),
        "4720": ({}, {"filer": "organization", "schedules": {
            "D": [{"amount": "1000", "managers": False}]}}),
        "5227": ({}, {"kind": "lead", "income": {"1": "1000"}}),
    }


class NicheCalcsExemptTests(unittest.TestCase):
    def test_every_adapter_refuses_blank_and_incomplete_inputs(self):
        for form, fn in FORMS.items():
            with self.subTest(form=form):
                for entries, answers in (({}, {}), ({"1": "1"}, {}), ({}, {"unused": True})):
                    with self.assertRaises(ValueError) as ctx:
                        fn(entries, answers)
                    self.assertTrue(str(ctx.exception).strip())

    def test_proposed_entry_lines_exist_on_the_screens(self):
        for form, lines in nc.ENTRY_LINES.items():
            names = {field.line for section in form_screens.sections_for(form)
                     for field in section.fields}
            self.assertEqual(set(lines) - names, set(), form)

    def test_successful_cases_return_results_and_printable_lines(self):
        cases = _success_cases()
        for form, (entries, answers) in cases.items():
            with self.subTest(form=form):
                result = FORMS[form](entries, answers)
                self.assertIn("lines", result)
                self.assertIn("result", result)
                printed, _unmapped = print_from_calc.entry_values(
                    form, result, page=nc.PAGES.get(form))
                self.assertIsInstance(printed, dict)

    def test_key_results(self):
        cases = _success_cases()
        out = {form: FORMS[form](*cases[form]) for form in cases}
        self.assertEqual(out["990"]["result"]["part11"]["10"], Decimal("1000.00"))
        self.assertEqual(out["990"]["lines"]["10"], Decimal("1000.00"))
        self.assertEqual(out["990ezb"]["result"]["listed"][0]["total"], Decimal("6000.00"))
        self.assertEqual(out["990pf"]["result"]["part5"]["9"], Decimal("1390.00"))
        self.assertEqual(out["990sa"]["lines"]["12"], Decimal("0.00"))
        self.assertEqual(out["990sc"]["result"]["limits"]["1f"], Decimal("20.00"))
        self.assertEqual(out["990sd"]["result"]["part11"]["5"], Decimal("900.00"))
        self.assertTrue(out["990se"]["result"]["I"]["3"])
        self.assertEqual(out["990sf"]["result"]["part4"]["forms_to_consider"], [])
        self.assertEqual(out["990sg"]["result"]["part2"]["line11"], Decimal("0.00"))
        self.assertEqual(out["990sh"]["result"]["part3_line7"], Decimal("60.00"))
        self.assertEqual(out["990si"]["result"]["part3"]["total_cash"], Decimal("6000.00"))
        self.assertFalse(out["990sj"]["result"]["part1_and_3"]["part1"]["4a"])
        self.assertEqual(out["990sk"]["result"]["part3"][0]["6"], Decimal("30"))
        self.assertEqual(out["990sl"]["result"]["schedule_l"]["I_2"], Decimal("100.00"))
        self.assertEqual(out["990sm"]["result"]["column_c_total"], Decimal("500.00"))
        self.assertEqual(out["990sn"]["result"]["part_iii_explanations"], ())
        self.assertEqual(out["990so"]["result"]["count"], 1)
        self.assertEqual(out["990t"]["result"]["11"], Decimal("9000.00"))
        self.assertEqual(out["990t"]["result"]["part2"]["1"], Decimal("1890.00"))
        self.assertEqual(out["990tsa"]["lines"]["18"], Decimal("1000.00"))
        self.assertEqual(out["4720"]["result"]["part_i"]["3"], Decimal("100.00"))
        self.assertEqual(out["5227"]["result"]["part_i"]["8"], Decimal("1000.00"))
        self.assertEqual(out["5227"]["lines"]["24b"], Decimal("1000.00"))

    def test_screen_entries_feed_990t_and_5227(self):
        schedule = schedule_a(part1={"1a": "10000"})
        returned = nc.form990t_adapter(
            {"6a": "500", "5a": "25"}, {"entity": "corporation", "schedules": [schedule]})
        self.assertEqual(returned["result"]["part3"]["7"], Decimal("500.00"))
        self.assertEqual(returned["result"]["part3"]["6a"], Decimal("500.00"))
        self.assertEqual(returned["result"]["part3"]["5a"], Decimal("25.00"))
        returned = nc.form5227_adapter({"1": "2500"}, {"kind": "lead"})
        self.assertEqual(returned["result"]["part_i"]["8"], Decimal("2500.00"))

    def test_json_answers_and_raw_schedule_inputs(self):
        import json
        out = nc.form990_adapter({}, {
            "revenue": json.dumps({"1a": "1000"}), "expenses": "{}", "beginning": "{}",
            "end": json.dumps({"1": "1000", "29": "1000"}),
            "net_assets_style": "other", "all_columns": "no"})
        self.assertEqual(out["result"]["part11"]["10"], Decimal("1000.00"))
        out = nc.form990t_adapter({}, {"entity": "corporation", "schedules": json.dumps([
            {"part1": {"1a": "10000"}}])})
        self.assertEqual(out["result"]["11"], Decimal("9000.00"))
        out = nc.form5227_adapter({"1": "2500"}, {"kind": "lead", "income": "{}"})
        self.assertEqual(out["result"]["part_i"]["8"], Decimal("2500.00"))

    def test_990t_requires_schedules_and_5227_requires_kind(self):
        with self.assertRaises(ValueError):
            nc.form990t_adapter({}, {"entity": "corporation", "schedules": []})
        with self.assertRaises(ValueError):
            nc.form5227_adapter({"1": "2500"}, {})


if __name__ == "__main__":
    unittest.main()
