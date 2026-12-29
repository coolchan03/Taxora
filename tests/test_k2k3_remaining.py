"""Schedules K-2/K-3 (Form 1065) 2025 remaining parts: hand-checked synthetic tests.

Rules are from the pinned 2025 Schedule K-2/K-3 forms and instructions (f1065sk2--2025.pdf
pages 12-19, f1065sk3--2025.pdf pages 13-21, i1065s23--2025.pdf pages 27-44,
i1065sk3--2025.pdf pages 13-21) and Form 1118 Schedule D (f1118--2025.pdf page 4,
i1118--2025.pdf pages 18-19). Values are synthetic.
"""
import unittest
from decimal import Decimal as D

from taxora import k2k3_remaining as k, niche_calcs_k2k3_1065 as adapter


def zero_p8(unit="CFC", country="AA", share="0", total="0", taxes="0"):
    return {"unit": unit, "country": country, "share_net_income": share,
            "cfc_total_net_income": total, "current_year_taxes": taxes}


def p10_lines(lines, value_fn=None):
    """All lines present with entered columns; optional value_fn(line, column) -> leaf amount."""
    out = {}
    for line in lines:
        row = {}
        for column in k.P10_COLUMNS:
            row[column] = value_fn(line, column) if value_fn else "0"
        out[line] = row
    return out


class Part7Pfic(unittest.TestCase):
    def test_gain_loss_is_m_minus_n(self):
        r = k.pfic_disposition_rows([
            {"item": "A", "name": "PFIC 1", "amount_realized": "1000.00", "tax_basis": "800.00"},
            {"item": "B", "name": "PFIC 2"},
            {"item": "C", "amount_realized": "100.00", "tax_basis": "150.00"},
        ], reviewed=True)
        self.assertEqual([(row.get("gain_loss")) for row in r["rows"]], [D("200.00"), None, D("-50.00")])
        self.assertTrue(any("column (m)" in note for note in r["review"]))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "both column"):
            k.pfic_disposition_rows([{"amount_realized": "100"}], reviewed=True)
        with self.assertRaisesRegex(ValueError, "negative"):
            k.pfic_disposition_rows([{"amount_realized": "100", "tax_basis": "-1.00"}], reviewed=True)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            k.pfic_disposition_rows([{"amount_realized": "100", "tax_basis": "0"}], reviewed=False)
        with self.assertRaisesRegex(ValueError, "list"):
            k.pfic_disposition_rows({"amount_realized": "100"}, reviewed=True)


class Part8Section960(unittest.TestCase):
    DATA = {
        "line1": {"a": [zero_p8("FDE", "AA", "100", "100", "20")]},
        "line3": [zero_p8("CFC", "ZZ", "300", "300", "0")],
    }

    def test_line_totals_and_line5(self):
        r = k.part8_960(self.DATA, reviewed=True)
        self.assertEqual(r["lines"]["1a"]["total"],
                         {"share_net_income": D("100.00"), "cfc_total_net_income": D("100.00"),
                          "current_year_taxes": D("20.00")})
        self.assertEqual(r["lines"]["3"]["total"]["share_net_income"], D("300.00"))
        self.assertEqual(r["5"], {"share_net_income": D("400.00"), "cfc_total_net_income": D("400.00"),
                                  "current_year_taxes": D("20.00")})
        self.assertTrue(any("line 5 Total" in note for note in r["review"]))

    def test_two_units_sum_in_line_total_and_line2(self):
        data = {
            "line1": {"g": [zero_p8("CFC", "AA", "100", "100", "0"),
                            zero_p8("CFC", "BB", "50", "50", "0")]},
            "line2": {"country": "AA", "share_net_income": "30", "cfc_total_net_income": "30",
                      "current_year_taxes": "3"},
            "line4": [zero_p8("CFC", "CC", "10", "10", "1")],
        }
        r = k.part8_960(data, reviewed=True)
        self.assertEqual(r["lines"]["1g"]["total"]["share_net_income"], D("150.00"))
        self.assertEqual(r["lines"]["2"]["total"]["current_year_taxes"], D("3.00"))
        self.assertEqual(r["5"]["share_net_income"], D("190.00"))
        self.assertEqual(r["5"]["current_year_taxes"], D("4.00"))
        self.assertTrue(any("line 5 Total" in note for note in r["review"]))
        three = {"line1": {"g": [zero_p8("CFC", "AA"), zero_p8("CFC", "BB"),
                                zero_p8("CFC", "CC")]}}
        self.assertTrue(any("expansion statement" in note
                            for note in k.part8_960(three, reviewed=True)["review"]))

    def test_k3_shares_example_7(self):
        half = {"numerator": 1, "denominator": 2}
        data = {"line1": {"a": [zero_p8("CFC", "AA", "100", "100", "20")]}}
        r = k.part8_schedules_k3(data, {"A": half, "B": half}, reviewed=True)
        a = r["k3"]["A"]["lines"]["1a"]["total"]
        b = r["k3"]["B"]["lines"]["1a"]["total"]
        # Example 7: each 50% partner reports 50u of net income, CFC total 100u, taxes $20.
        self.assertEqual((a["share_net_income"], a["cfc_total_net_income"], a["current_year_taxes"]),
                         (D("50.00"), D("100.00"), D("20.00")))
        self.assertEqual(b["share_net_income"], D("50.00"))
        self.assertEqual(r["k3"]["A"]["5"]["share_net_income"] + r["k3"]["B"]["5"]["share_net_income"],
                         D("100.00"))
        self.assertEqual(r["k2"]["5"]["share_net_income"], D("100.00"))
        self.assertTrue(any("not shared" in note for note in r["review"]))

    def test_k3_share_rounding_adds_to_k2(self):
        third = {"numerator": 1, "denominator": 3}
        data = {"line1": {"a": [zero_p8("CFC", "AA", "100", "100", "0")]}}
        r = k.part8_schedules_k3(data, {"A": third, "B": third, "C": third}, reviewed=True)
        got = [r["k3"][p]["5"]["share_net_income"] for p in "ABC"]
        self.assertEqual(got, [D("33.34"), D("33.33"), D("33.33")])
        self.assertEqual(sum(got), D("100.00"))

    def test_refusals(self):
        bad = [
            ({"line1": {"a": [{"unit": "CFC", "country": "AA", "share_net_income": "1"}]}}, "needs exactly"),
            ({"line1": {"a": [zero_p8("CFC", "OC")]}}, "country"),
            ({"line1": {"a": [zero_p8("CFC", "AA", "1", "1", "-1")]}}, "cannot be negative"),
            ({"line1": {"z": [zero_p8()]}}, "subline"),
            ({"line3": []}, "at least one unit"),
            ({"line2": {"country": "AA"}}, "needs country"),
        ]
        for data, text in bad:
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, text):
                    k.part8_960(data, reviewed=True)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            k.part8_960(self.DATA, reviewed=False)
        with self.assertRaisesRegex(ValueError, "add up to 1"):
            k.part8_schedules_k3(self.DATA, {"A": {"numerator": 1, "denominator": 2}}, reviewed=True)


class ScheduleD960d(unittest.TestCase):
    def test_single_row(self):
        r = k.schedule_d_960d(rows=[{
            "name": "CFC", "ein": "100012", "country": "AA", "functional_currency": "UUU",
            "tested_income_share": "800000.00", "cfc_tested_income": "1000000.00",
            "cfc_tested_foreign_taxes": "50000.00"}], gilti_inclusion="800000.00", reviewed=True)
        self.assertEqual((r["part1"][0]["7"], r["part1"][0]["9"]), (D("0.8"), D("40000.00")))
        self.assertEqual(r["part1_totals"], {"5": D("800000.00"), "9": D("40000.00")})
        self.assertEqual(r["part2"]["2"], D("1"))
        self.assertEqual(r["part2"]["3"], D("40000.00"))
        self.assertEqual(r["part2"]["4"], D("32000.00"))

    def test_two_rows_and_part2(self):
        r = k.schedule_d_960d(rows=[
            {"tested_income_share": "100.00", "cfc_tested_income": "100.00", "cfc_tested_foreign_taxes": "20.00"},
            {"tested_income_share": "50.00", "cfc_tested_income": "200.00", "cfc_tested_foreign_taxes": "80.00"},
        ], gilti_inclusion="75.00", reviewed=True)
        self.assertEqual(r["part1_totals"], {"5": D("150.00"), "9": D("40.00")})
        self.assertEqual(r["part2"]["2"], D("0.5"))
        self.assertEqual((r["part2"]["3"], r["part2"]["4"]), (D("20.00"), D("16.00")))

    def test_refusals(self):
        base = {"tested_income_share": "100", "cfc_tested_income": "100", "cfc_tested_foreign_taxes": "10"}
        with self.assertRaisesRegex(ValueError, "above zero"):
            k.schedule_d_960d(rows=[{**base, "cfc_tested_income": "0"}], gilti_inclusion="10", reviewed=True)
        with self.assertRaisesRegex(ValueError, "more than column 6"):
            k.schedule_d_960d(rows=[{**base, "tested_income_share": "101"}], gilti_inclusion="10", reviewed=True)
        with self.assertRaisesRegex(ValueError, "reviewed"):
            k.schedule_d_960d(rows=[base], gilti_inclusion="10", reviewed=False)
        with self.assertRaisesRegex(ValueError, "at least one"):
            k.schedule_d_960d(rows=[], gilti_inclusion="10", reviewed=True)


class Part9Beat(unittest.TestCase):
    def section2(self, c7="500.00", c8="100.00", c17="50.00", c18="25.00"):
        rows = {line: {"a": "0", "b": "0", "c": "0"} for line in k.P9_LINES}
        rows["7"]["c"], rows["8"]["c"] = c7, c8
        rows["17"], rows["18"] = {"c": c17}, {"c": c18}
        return rows

    def test_section1_c_is_a_minus_b_and_line19(self):
        s1 = {"1": {"a": "1000", "b": "600"}, "2": {"a": "500", "b": "0"}, "5": {"a": "250"}}
        r = k.part9_beat(section1=s1, section2=self.section2(), reviewed=True)
        self.assertEqual(r["section1"]["lines"]["1"], {"a": D("1000.00"), "b": D("600.00"), "c": D("400.00")})
        self.assertEqual(r["section1"]["lines"]["5"], {"a": D("250.00")})
        self.assertEqual(r["section2"]["sum_7_to_16_c"], D("600.00"))
        self.assertEqual(r["section2"]["line19"]["c"], D("525.00"))

    def test_reserved_line_must_be_zero(self):
        rows = self.section2()
        rows["20"] = {"c": "1.00"}
        with self.assertRaisesRegex(ValueError, "reserved"):
            k.part9_beat(section1={"1": {"a": "10", "b": "0"}}, section2=rows, reviewed=True)

    def test_negative_line19_and_missing_line(self):
        with self.assertRaisesRegex(ValueError, "below zero"):
            k.part9_beat(section1={"1": {"a": "10", "b": "0"}},
                         section2=self.section2(c7="0", c8="0", c17="10", c18="0"), reviewed=True)
        rows = self.section2()
        del rows["9"]
        with self.assertRaisesRegex(ValueError, "line 9"):
            k.part9_beat(section1={"1": {"a": "10", "b": "0"}}, section2=rows, reviewed=True)

    def test_worksheet_b_line18(self):
        r = k.part9_line18_worksheet_b([
            {"benefit": "1000.00", "treaty_rate_percent": "15"},
            {"benefit": "2000.00", "treaty_rate_percent": "10"}], reviewed=True)
        self.assertEqual([(x["column_d"], x["column_e"]) for x in r["rows"]],
                         [(D("0.5000"), D("500.00")), (D("0.3333"), D("666.60"))])
        self.assertEqual(r["total"], D("1166.60"))
        with self.assertRaisesRegex(ValueError, "above 30"):
            k.part9_line18_worksheet_b([{"benefit": "1", "treaty_rate_percent": "31"}], reviewed=True)


class Part10ForeignPartner(unittest.TestCase):
    def test_totals_and_section3_start(self):
        def gross(line, column):
            return "1000" if (line == "1" and column == "a") else \
                "400" if (line == "1" and column == "c") else \
                "200" if (line == "1" and column == "d") else \
                "50" if (line == "1" and column == "e") else "0"

        def ded(line, column):
            return "300" if (line == "1" and column == "a") else \
                "150" if (line == "1" and column == "c") else \
                "50" if (line == "1" and column == "d") else "0"

        r = k.part10_foreign_partner(
            gross_income=p10_lines([str(i) for i in range(1, 21)], gross),
            deductions=p10_lines([str(i) for i in range(1, 24)], ded), reviewed=True)
        self.assertEqual(r["21"]["a"], D("1000.00"))
        self.assertEqual(r["21"]["c"], D("400.00"))
        self.assertEqual(r["24"]["c"], D("150.00"))
        self.assertEqual(r["25"]["a"], D("700.00"))
        self.assertEqual(r["25"]["c"], D("250.00"))
        self.assertEqual(r["25"]["d"], D("150.00"))
        self.assertEqual(r["section3_start"], {"1a": D("600.00"), "1b": D("1000.00")})

    def test_reserved_and_missing_line_refusals(self):
        gi = p10_lines([str(i) for i in range(1, 21)])
        de = p10_lines([str(i) for i in range(1, 24)])
        de["19"]["a"] = "1.00"
        with self.assertRaisesRegex(ValueError, "reserved"):
            k.part10_foreign_partner(gross_income=gi, deductions=de, reviewed=True)
        del gi["20"]
        with self.assertRaisesRegex(ValueError, "line 20"):
            k.part10_foreign_partner(gross_income=gi, deductions=p10_lines([str(i) for i in range(1, 24)]),
                                     reviewed=True)
        with self.assertRaisesRegex(ValueError, "reserved"):
            k.part10_foreign_partner(gross_income=p10_lines([str(i) for i in range(1, 21)]),
                                     deductions=p10_lines([str(i) for i in range(1, 24)]),
                                     section4_reserved={"1": "0.01"}, reviewed=True)


class Part11And12(unittest.TestCase):
    def test_part11_rounds_up_to_four_decimals(self):
        r = k.part11_871m(periods=[
            {"begin": "2025-01-01", "end": "2025-06-30", "dividends": "0.12344",
             "dividend_equivalents": "0.0075"},
            {"dividends": "1", "dividend_equivalents": "0"}], covered=True, units="1000", reviewed=True)
        self.assertEqual(r["line3"][0]["dividends"], D("0.1235"))
        self.assertEqual(r["line3"][0]["total"], D("0.1310"))
        self.assertEqual(r["line3"][1]["total"], D("1.0000"))
        self.assertEqual((r["covered"], r["units"]), (True, D("1000")))
        with self.assertRaisesRegex(ValueError, "four|negative|negative|negative|negative|1 to 4"):
            k.part11_871m(periods=[], reviewed=True)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            k.part11_871m(periods=[{"dividends": "-0.1", "dividend_equivalents": "0"}], reviewed=True)
        with self.assertRaisesRegex(ValueError, "1 to 4"):
            k.part11_871m(periods=[{"dividends": "0", "dividend_equivalents": "0"}] * 5, reviewed=True)

    def test_part12_tax_and_line6(self):
        r = k.part12_qdd(lines={
            "1": {"gross": "10000.00", "rate": "0.30"},
            "2": {"gross": "333.33", "rate": "0.1"},
            "5a": {"gross": "1000.00", "rate": "0.30"},
            "5b": {"gross": "2000.00", "rate": "0.15"},
        }, reviewed=True)
        self.assertEqual(r["lines"]["1"]["tax"], D("3000.00"))
        self.assertEqual(r["lines"]["2"]["tax"], D("33.33"))
        self.assertEqual(r["6"], D("600.00"))
        with self.assertRaisesRegex(ValueError, "0 to 1"):
            k.part12_qdd(lines={"1": {"gross": "1", "rate": "1.5"}}, reviewed=True)
        with self.assertRaisesRegex(ValueError, "Unknown Part XII line"):
            k.part12_qdd(lines={"5": {"gross": "1", "rate": "0.3"}}, reviewed=True)
        with self.assertRaisesRegex(ValueError, "needs gross and rate"):
            k.part12_qdd(lines={"1": {"gross": "1"}}, reviewed=True)


class Adapters(unittest.TestCase):
    def test_blank_non_mapping_and_unknown_parts(self):
        for function in (adapter.form1065sk2, adapter.form1065sk3):
            with self.assertRaises(ValueError):
                function({}, {})
            with self.assertRaises(ValueError):
                function({}, ["not", "a", "mapping"])
        with self.assertRaisesRegex(ValueError, "Unknown Schedule K-2/K-3 part"):
            adapter.form1065sk2({}, {"part99": {}})
        with self.assertRaisesRegex(ValueError, "Unknown Schedule K-2/K-3 part"):
            adapter.form1065sk3({}, {"part99": {}})

    def test_k2_dispatch(self):
        r = adapter.form1065sk2({}, {
            "part7": {"rows": [{"item": "A", "amount_realized": "100", "tax_basis": "80"}]},
            "part11": {"periods": [{"dividends": "0.1000", "dividend_equivalents": "0.0100"}],
                       "units": "50"},
        })
        self.assertEqual(r["parts"]["part7"]["rows"][0]["gain_loss"], D("20.00"))
        self.assertEqual(r["parts"]["part11"]["line3"][0]["total"], D("0.1100"))
        self.assertEqual(r["parts"]["part11"]["units"], D("50"))
        self.assertEqual(r["lines"], {})

    def test_k3_dispatch_parts_and_deemed_paid(self):
        half = {"numerator": 1, "denominator": 2}
        r = adapter.form1065sk3({}, {
            "part7": [{"item": "B", "amount_realized": "50", "tax_basis": "55"}],
            "part8": {"k2": {"line1": {"a": [zero_p8("CFC", "AA", "100", "100", "20")]}},
                      "shares": {"A": half, "B": half}},
            "part12": {"2": {"gross": "100.00", "rate": "0.30"}},
            "part13": {"outside_ordinary": "100", "line2": "80", "outside_capital": "0",
                       "line3": "0", "line4": "0", "line5": "0", "line7": "0",
                       "foreign_corporation": False},
            "deemed_paid": {"column6_net_income": "100", "column7_taxes_usd": "20",
                            "column8a_inclusion": "50"},
        })
        self.assertEqual(r["parts"]["part7"]["rows"][0]["gain_loss"], D("-5.00"))
        self.assertEqual(r["parts"]["part8"]["k3"]["A"]["5"]["share_net_income"], D("50.00"))
        self.assertEqual(r["parts"]["part12"]["6"], D("0.00"))
        self.assertEqual(r["parts"]["part13"]["ordinary_eci_included"], D("80.00"))
        self.assertEqual(r["parts"]["deemed_paid"]["column10"], D("10.00"))

    def test_json_string_answers(self):
        import json
        parts = json.dumps({
            "part7": [{"item": "A", "amount_realized": "10", "tax_basis": "9"}],
            "part11": [{"dividends": "0.1000", "dividend_equivalents": "0.0100"}],
            "part8": {"line1": {"a": [zero_p8("CFC", "AA", "100", "100", "20")]}},
        })
        r = adapter.form1065sk2({}, {"parts": parts})
        self.assertEqual(r["parts"]["part7"]["rows"][0]["gain_loss"], D("1.00"))
        self.assertEqual(r["parts"]["part11"]["line3"][0]["total"], D("0.1100"))
        self.assertEqual(r["parts"]["part8"]["5"]["share_net_income"], D("100.00"))
        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            adapter.form1065sk2({}, {"parts": "{not json"})

    def test_entry_lines_have_screens(self):
        from taxora import form_screens
        for form, lines in adapter.ENTRY_LINES.items():
            self.assertIn(form, form_screens.TITLES)
            self.assertEqual(lines, ())


if __name__ == "__main__":
    unittest.main()
