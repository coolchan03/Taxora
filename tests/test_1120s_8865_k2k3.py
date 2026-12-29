"""Hand-checked synthetic tests for Schedules K-2/K-3 (Forms 1120-S and 8865).

Sources: the pinned 2025 forms f1120sk2--2025.pdf, f1120sk3--2025.pdf,
f8865sk2--2025.pdf, f8865sk3--2025.pdf and instructions i1120s23--2025.pdf,
i1120sk3--2025.pdf, i8865k23--2025.pdf. All facts are synthetic.
"""
from decimal import Decimal as D
import json
import unittest

from taxora import form_screens
from taxora import form1120s_k2k3 as s
from taxora import form8865_k2k3 as p
from taxora import niche_calcs_k2k3 as a

HALF = {"A": {"numerator": 1, "denominator": 2}, "B": {"numerator": 1, "denominator": 2}}
THIRDS = {"A": {"numerator": 1, "denominator": 3}, "B": {"numerator": 1, "denominator": 3},
          "C": {"numerator": 1, "denominator": 3}}
TAX_CELLS = ("b_us", "b_foreign", "c_us", "c_foreign", "c_partner", "d_us", "d_foreign",
             "d_partner", "e_us", "e_foreign", "e_partner", "f")


def cells(**changes):
    out = {c: "0.00" for c in TAX_CELLS}
    out.update(changes)
    return out


def pfic_row():
    return {
        "name": "PFIC Co", "id": "98-1111111",
        "section1": {"address": "1 Main St", "tax_year_begin": "20250101", "tax_year_end": "20251231",
                     "share_class": "common", "dates_acquired": "20250102", "election_code": "QEF",
                     "shares_end": "100.00", "value_end": "1000.00", "insurance_1297f2": False,
                     "marketable_stock": False, "cfc": False, "income_or_asset_test": True},
        "section2": {"c": "10.00", "d": "2.00", "e": "900.00", "f": "1000.00", "g": "20250102",
                     "h": "0.00", "i": "", "j": "0.00", "k": "0.00", "l": "", "m": "500.00", "n": "400.00"},
    }


def dist_row(**changes):
    row = {"name": "Foreign Co", "id": "98-1234567", "date": "20250630", "currency": "EUR",
           "e": "1000.00", "f": "800.00", "g": "1.10", "j_qualified": True}
    row.update(changes)
    return row


def inc_input(**changes):
    out = {"separate_category": "PAS", "us_source": False,
           "cfcs": [{"name": "CFC", "id": "98-7654321", "tax_year_end": "20251231",
                     "columns": {c: "100.00" for c in p._INC_COLUMNS}}]}
    out.update(changes)
    return out


def s960_lines():
    return {"1a": [{"country": "XX", "unit": "Country X FDE", "ii": "100.00", "iii": "100.00", "iv": "20.00"}],
            "3": [{"country": "ZZ", "unit": "CFC", "ii": "300.00", "iii": "300.00", "iv": "0.00"}]}


def s2_columns(**overrides):
    row = {"1": "100.00", "2": "0.00", "3": "10.00", "4": "0.00", "5": "0.00",
           "6b": "20.00", "6c": "30.00", "6d": "40.00", "7": "10.00", "8": "20.00"}
    row.update(overrides)
    return {"columns": {c: dict(row) for c in ("a", "b", "c", "d", "e", "f")}}


def s1_inputs(line32="1500.00", us="1500.00", foreign="0.00"):
    def row(amount):
        return {"sic": "3571", "columns": {"a": amount, "b": "0.00", "c": "0.00",
                                           "d": "0.00", "e": "0.00", "f": "0.00"}}
    return {"gross_receipts": [row("0.00")], "rd_us": [row(us)],
            "rd_foreign": [row(foreign)] if foreign != "0.00" else []}


def beat_section1():
    sec = {str(i): {"a": "100.00", "b": "40.00"} for i in range(1, 5)}
    sec["5"] = {"a": "10.00", "b": "20.00", "c": "30.00"}
    return sec


def beat_section2():
    rows = {k: {"a": "1.00", "b": "2.00", "c": "3.00"}
            for k in ("7", "8", "9", "10a", "10b", "11", "12", "13", "14a", "14b", "15", "16")}
    rows["17"] = {"a": "0.00", "b": "0.00", "c": "5.00"}
    rows["18"] = {"a": "0.00", "b": "0.00", "c": "1.00"}
    return rows


def part4_lines():
    s1 = {k: "0.00" for k in p._P4S1_LINES}
    s1["1"] = "100.00"
    s1["3a"] = "20.00"
    s2 = {"9": {"a": "10.00", "b": "20.00", "c": "30.00"},
          "10": {"a": "1.00", "b": "2.00", "c": "3.00"},
          "11": {"a": "1.00", "b": "1.00", "c": "1.00"}, "12": {"d": "5.00"}}
    s3 = {"13A": {"a": "1.00", "b": "2.00", "c": "3.00"}, "13B": {"a": "0.00", "b": "0.00", "c": "0.00"},
          "13C": {"c": "4.00"}, "14A": {"a": "10.00", "b": "10.00", "c": "10.00"},
          "14B": {"a": "0.00", "b": "0.00", "c": "0.00"}, "14C": {"a": "1.00", "b": "1.00", "c": "1.00"},
          "14D": {"a": "1.00", "b": "1.00", "c": "1.00"}, "14E": {"a": "1.00", "b": "1.00", "c": "1.00"},
          "15A": {"sic": "357", "a": "1.00", "b": "2.00", "c": "3.00"},
          "15B": {"sic": "", "a": "0.00", "b": "0.00", "c": "0.00"},
          "15C": {"sic": "", "a": "0.00", "b": "0.00", "c": "0.00"},
          "16A": {"sic": "357", "amount": "1.00"}, "16B": {"sic": "", "amount": "0.00"},
          "16C": {"sic": "", "amount": "0.00"}}
    return {"section1": {"lines": s1}, "section2": {"lines": s2}, "section3": {"lines": s3}}


def full_1120s_data():
    part2 = [{"line": "1", "column": "a", "amount": "40000.00", "country": "US"},
             {"line": "2", "column": "d", "amount": "1000.00", "country": "AA"},
             {"line": "32", "column": "a", "amount": "1500.00", "sic": "3571"},
             {"line": "25", "column": "a", "amount": "500.00"}]
    return {
        "part2": part2,
        "part3": {"section1": s1_inputs(), "section2": s2_columns(),
                  "section3": {"method": "paid",
                               "line1": [{"country": "AA", "type": "WHTD",
                                          "amounts": cells(e_foreign="100.00")}],
                               "line2": {"A": cells(e_foreign="-10.00")}, "line3": []}},
        "part4": [dist_row()], "part5": inc_input(), "part6": [pfic_row()],
        "part7": {"cfc_id": "98-7654321", "separate_category": "PAS", "passive_grouping": "i",
                  "lines": s960_lines()},
    }


def full_8865_data():
    return {
        "part2": [{"line": "5", "column": "a", "amount": "100.00"},
                  {"line": "1", "column": "a", "amount": "1000.00", "country": "US"},
                  {"line": "32", "column": "a", "amount": "100.00", "sic": "3571"}],
        "part3": {"section1": s1_inputs(line32="100.00", us="100.00"), "section2": s2_columns(),
                  "section3": {"columns": {c: {"1": "10.00", "2": "5.00", "3": "1.00", "4": "2.00"}
                                            for c in ("a", "b", "c", "d", "e")}},
                  "section4": {"method": "paid",
                               "line1": [{"country": "AA", "type": "WHTD",
                                          "amounts": cells(e_partner="100.00")}],
                               "line2": {}, "line3": []},
                  "section5": {"lines": {k: {c: "1.00" for c in "abcdefg"} for k in ("1", "2")}}},
        "part4": part4_lines(),
        "part5": [dist_row()], "part6": inc_input(),
        "part7": [pfic_row()],
        "part8": {"section1": beat_section1(), "section2": beat_section2()},
    }


class InventoryTests(unittest.TestCase):
    def test_entry_lines_exist_on_screens(self):
        for form, lines in a.ENTRY_LINES.items():
            names = {f.line for section in form_screens.sections_for(form) for f in section.fields}
            self.assertEqual(set(lines) - names, set(), form)

    def test_pinned_2025_sources_are_in_the_manifest(self):
        manifest = json.load(open("data/irs-2025-pdf-sha256.json"))
        files = {item["file"] for item in manifest["files"]}
        for name in ("f1120sk2--2025.pdf", "f1120sk3--2025.pdf", "i1120s23--2025.pdf",
                     "f8865sk2--2025.pdf", "f8865sk3--2025.pdf", "i8865k23--2025.pdf"):
            self.assertIn(name, files)

    def test_blank_adapters_refuse(self):
        for func in (a.form1120sk2, a.form1120sk3, a.form8865sk2, a.form8865sk3):
            with self.assertRaises(ValueError):
                func({}, {})
            with self.assertRaises(ValueError):
                func({}, ["not", "a", "mapping"])


class Form1120sTests(unittest.TestCase):
    def test_part2_totals_country_rows_and_k3_split(self):
        items = [{"line": "1", "column": "a", "amount": "40000.00", "country": "US"},
                 {"line": "2", "column": "d", "amount": "10000.00", "country": "AA"},
                 {"line": "2", "column": "d", "amount": "15000.00", "country": "YY"},
                 {"line": "6", "column": "c", "amount": "500.00", "country": "FR"},
                 {"line": "25", "column": "a", "amount": "12000.00"},
                 {"line": "32", "column": "a", "amount": "1500.00", "sic": "3571"},
                 {"line": "41", "column": "f", "amount": "800.00"}]
        result = s.part2(items)
        lines = result["lines"]
        self.assertEqual(lines["24"]["total"]["g"], D("65500.00"))
        self.assertEqual(lines["54"]["total"]["g"], D("14300.00"))
        self.assertEqual(lines["55"]["total"]["g"], D("51200.00"))
        rows = {r["country"]: r for r in lines["24"]["rows"]}
        self.assertEqual((rows["AA"]["d"], rows["YY"]["d"], rows["FR"]["c"], rows["US"]["a"]),
                         (D("10000.00"), D("15000.00"), D("500.00"), D("40000.00")))
        split = s.part2_k3(items, HALF)
        for key in ("24", "54", "55"):
            self.assertEqual(sum(split["k3"][sid]["lines"][key]["total"]["g"] for sid in HALF),
                             split["k2"]["lines"][key]["total"]["g"])
        self.assertEqual(split["k3"]["A"]["lines"]["24"]["total"]["g"], D("32750.00"))

    def test_part2_special_allocation_moves_line_to_one_shareholder(self):
        items = [{"line": "1", "column": "a", "amount": "1000.00", "country": "US"}]
        split = s.part2_k3(items, HALF, special={"1": {"A": {"numerator": 1, "denominator": 1},
                                                       "B": {"numerator": 0, "denominator": 1}}})
        self.assertEqual(split["k3"]["A"]["lines"]["24"]["total"]["g"], D("1000.00"))
        self.assertEqual(split["k3"]["B"]["lines"]["24"]["total"]["g"], D("0.00"))

    def test_part2_refusals(self):
        bad = [
            ([{"line": "9", "column": "a", "amount": "1.00", "country": "US"}], "reserved"),
            ([{"line": "22", "column": "a", "amount": "1.00", "country": "US"}], "reserved"),
            ([{"line": "24", "column": "a", "amount": "1.00", "country": "US"}], "figured"),
            ([{"line": "6", "column": "a", "amount": "1.00", "country": "FR"}], "takes the code US"),
            ([{"line": "6", "column": "c", "amount": "1.00", "country": "US"}], "foreign country"),
            ([{"line": "6", "column": "c", "amount": "1.00", "country": "XX"}], "foreign country"),
            ([{"line": "32", "column": "a", "amount": "1.00"}], "SIC code"),
            ([{"line": "16", "column": "a", "amount": "1.00", "country": "US"}], "takes no country"),
            ([{"line": "1", "column": "e", "amount": "1.00", "country": "FR"}], "category code"),
            ([{"line": "1", "column": "b", "amount": "1.00", "country": "XX"}], "foreign country"),
        ]
        for items, text in bad:
            with self.subTest(items=items), self.assertRaisesRegex(ValueError, text):
                s.part2(items)
        self.assertEqual(s.part2([{"line": "1", "column": "e", "amount": "1.00", "country": "FR"}],
                                 category_code="901j")["lines"]["1"]["total"]["e"], D("1.00"))
        self.assertEqual(s.part2([{"line": "1", "column": "f", "amount": "1.00", "country": "XX"}]
                                 )["lines"]["1"]["total"]["f"], D("1.00"))

    def test_section1_tie_and_k3_line32_tie(self):
        part2 = [{"line": "32", "column": "a", "amount": "1500.00", "sic": "3571"}]
        data = {"part2": part2, "part3": {"section1": s1_inputs(us="1000.00", foreign="500.00")}}
        out = s.build_k2(data, reviewed=True)
        sec1 = out["part3"]["section1"]
        self.assertEqual((sec1["line2_total"], sec1["line2A_by_column"]["g"], sec1["line2B_by_column"]["g"]),
                         (D("1500.00"), D("1000.00"), D("500.00")))
        k3 = s.build_k3(data, shares=HALF, reviewed=True)
        self.assertEqual(k3["k3"]["A"]["part3"]["section1"]["line2_total"], D("750.00"))
        with self.assertRaisesRegex(ValueError, "must add up"):
            s.part3_section1(**s1_inputs(), part2_line32_total="1400.00", reviewed=True)
        with self.assertRaisesRegex(ValueError, "must add up"):
            s.build_k3(data, shares=THIRDS, reviewed=True)

    def test_section2_arithmetic_and_refusals(self):
        out = s.part3_section2(**s2_columns(), reviewed=True)
        self.assertEqual(out["columns"]["a"]["6a"], D("90.00"))
        self.assertEqual(out["total"]["6a"], D("540.00"))
        self.assertEqual(out["total"]["6b"], D("120.00"))
        with self.assertRaisesRegex(ValueError, "line 2 is reserved"):
            s.part3_section2(**s2_columns(**{"2": "1.00"}), reviewed=True)
        with self.assertRaisesRegex(ValueError, "more than line 6a"):
            s.part3_section2(**s2_columns(**{"6b": "91.00"}), reviewed=True)
        split = s.part3_section2_k3(s2_columns(), HALF)
        self.assertEqual(split["k3"]["A"]["total"]["6a"], D("270.00"))
        self.assertEqual(split["k3"]["B"]["columns"]["a"]["6a"], D("45.00"))

    def test_section3_foreign_taxes_and_k3(self):
        q = {"method": "paid",
             "line1": [{"country": "AA", "type": "WHTD", "amounts": cells(e_foreign="100.00")}],
             "line2": {"A": cells(e_foreign="-10.00")},
             "line3": [{"country": "CA", "related_year": "2024", "date_paid": "2025-03-01",
                        "contested": False, "aar_filed": False, "amounts": cells(e_foreign="5.00")}]}
        out = s.part3_section3(q)
        self.assertEqual((out["line1"]["total"]["g"], out["line2"]["total"]["g"], out["line3"]["total"]["g"]),
                         (D("100.00"), D("-10.00"), D("5.00")))
        self.assertTrue(any("statement" in n for n in out["review"]))
        split = s.part3_section3_k3(q, HALF)
        self.assertEqual(split["k3"]["A"]["line1"]["total"]["g"], D("50.00"))
        self.assertEqual(split["k3"]["B"]["line2"]["total"]["g"], D("-5.00"))
        with self.assertRaisesRegex(ValueError, "negative numbers"):
            s.part3_section3({"method": "paid", "line1": [{"country": "AA", "type": "WHTD",
                                                            "amounts": cells(e_foreign="1.00")}],
                              "line2": {"A": cells(e_foreign="1.00")}})
        with self.assertRaisesRegex(ValueError, "type of tax"):
            s.part3_section3({"method": "paid", "line1": [{"country": "AA", "type": "BAD",
                                                            "amounts": cells(e_foreign="1.00")}]})
        with self.assertRaisesRegex(ValueError, "category code"):
            s.part3_section3({"method": "paid", "line1": [{"country": "AA", "type": "WHTD",
                                                            "amounts": cells(f="1.00")}]})
        with self.assertRaisesRegex(ValueError, "paid or accrued"):
            s.part3_section3({"method": "cash", "line1": [{"country": "AA", "type": "WHTD",
                                                            "amounts": cells(e_foreign="1.00")}]})

    def test_part4_distributions_and_k3_pfic(self):
        out = s.part4_distributions([dist_row()], reviewed=True)
        self.assertEqual((out["total_h"], out["total_i"]), (D("1100.00"), D("880.00")))
        split = s.part4_distributions_k3([dist_row()], HALF, reviewed=True,
                                         pfic_as_to_shareholder={"A": True, "B": False})
        self.assertEqual(split["k3"]["A"]["ordinary_dividends"], D("440.00"))
        self.assertEqual(split["k3"]["A"]["qualified_dividends"], D("0.00"))
        self.assertEqual(split["k3"]["B"]["qualified_dividends"], D("440.00"))
        self.assertEqual(split["k3"]["B"]["total_h"], D("550.00"))
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            s.part4_distributions([dist_row(e="500.00", f="600.00")], reviewed=True)
        with self.assertRaisesRegex(ValueError, "real calendar date"):
            s.part4_distributions([dist_row(date="20250230")], reviewed=True)
        with self.assertRaisesRegex(ValueError, "ISO 4217"):
            s.part4_distributions([dist_row(currency="eur")], reviewed=True)
        with self.assertRaisesRegex(ValueError, "PFIC"):
            s.part4_distributions_k3([dist_row()], HALF, reviewed=True, pfic_as_to_shareholder={"A": True})

    def test_part5_inclusions_and_k3(self):
        out = s.part5_inclusions(**inc_input(), reviewed=True)
        self.assertEqual(out["line1_total"]["g"], D("100.00"))
        split = s.part5_inclusions_k3(**inc_input(), shares=HALF, reviewed=True)
        self.assertEqual(split["k3"]["A"]["line1_total"]["g"], D("50.00"))
        self.assertEqual(sum(split["k3"][sid]["line1_total"]["g"] for sid in HALF), D("100.00"))
        with self.assertRaisesRegex(ValueError, "at most 11"):
            s.part5_inclusions(separate_category="PAS", us_source=False,
                               cfcs=[inc_input()["cfcs"][0]] * 12, reviewed=True)
        with self.assertRaisesRegex(ValueError, "FOREIGNUS"):
            s.part5_inclusions(separate_category="PAS", us_source=False,
                               cfcs=[{"name": "CFC", "id": "FOREIGNUS", "tax_year_end": "20251231",
                                      "columns": {c: "0.00" for c in s._INC_COLUMNS}}], reviewed=True)

    def test_part6_pfic_o_equals_m_minus_n_and_k3(self):
        out = s.part6_pfic([pfic_row()], reviewed=True)
        self.assertEqual(out["rows"][0]["section2"]["o"], D("100.00"))
        split = s.part6_pfic_k3([pfic_row()], HALF, reviewed=True)
        self.assertEqual(split["k3"]["A"]["rows"][0]["section2"]["o"], D("50.00"))
        self.assertEqual(split["k3"]["A"]["rows"][0]["section1"]["shares_end"], D("50.00"))
        bad = pfic_row()
        del bad["section2"]["m"]
        with self.assertRaisesRegex(ValueError, "Section 2 column"):
            s.part6_pfic([bad], reviewed=True)
        duplicate = [pfic_row(), pfic_row()]
        with self.assertRaisesRegex(ValueError, "listed twice"):
            s.part6_pfic(duplicate, reviewed=True)

    def test_part7_section960_line5_and_k3(self):
        out = s.part7_section960(cfc_id="98-7654321", separate_category="PAS", passive_grouping="i",
                                 lines=s960_lines(), reviewed=True)
        self.assertEqual(out["line5"], {"ii": D("400.00"), "iii": D("400.00"), "iv": D("20.00")})
        split = s.part7_section960_k3(cfc_id="98-7654321", separate_category="PAS", passive_grouping="i",
                                      lines=s960_lines(), shares=HALF, reviewed=True)
        self.assertEqual(split["k3"]["A"]["line5"]["ii"], D("200.00"))
        with self.assertRaisesRegex(ValueError, "line C needs"):
            s.part7_section960(cfc_id="98-7654321", separate_category="PAS", lines=s960_lines(), reviewed=True)
        with self.assertRaisesRegex(ValueError, "must be PAS"):
            s.part7_section960(cfc_id="98-7654321", separate_category="XYZ", lines=s960_lines(), reviewed=True)
        with self.assertRaisesRegex(ValueError, "at most 2"):
            s.part7_section960(cfc_id="98-7654321", separate_category="GEN",
                               lines={"1a": [{"country": "XX", "ii": "1.00", "iii": "1.00", "iv": "0.00"}] * 3},
                               reviewed=True)

    def test_full_k3_and_adapter(self):
        data = full_1120s_data()
        k2 = s.build_k2(data, reviewed=True)
        self.assertEqual(k2["part2"]["lines"]["24"]["total"]["g"], D("41000.00"))
        k3 = s.build_k3(data, shares=HALF, reviewed=True, pfic_as_to_shareholder={"A": True, "B": False})
        self.assertEqual(k3["k3"]["A"]["part2"]["lines"]["24"]["total"]["g"], D("20500.00"))
        self.assertEqual(k3["k3"]["A"]["part7"]["line5"]["iii"], D("200.00"))
        self.assertEqual(k3["k3"]["B"]["part4"]["qualified_dividends"], D("440.00"))
        with self.assertRaisesRegex(ValueError, "reviewed"):
            s.build_k2(data, reviewed=False)
        with self.assertRaisesRegex(ValueError, "Unknown Schedule K-2"):
            s.build_k2({**data, "bogus": 1}, reviewed=True)
        result = a.form1120sk3({}, {"part2": json.dumps(data["part2"]),
                                    "part3": data["part3"], "part4": data["part4"],
                                    "part5": data["part5"], "part6": data["part6"],
                                    "part7": data["part7"], "shares": HALF,
                                    "pfic_as_to_shareholder": {"A": True, "B": False}})
        self.assertEqual(result["k2"]["part2"]["lines"]["24"]["total"]["g"], D("41000.00"))
        with self.assertRaisesRegex(ValueError, "Shares"):
            a.form1120sk3({}, {"part2": data["part2"]})
        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            a.form1120sk2({}, {"part2": "[not json"})
        with self.assertRaisesRegex(ValueError, "Unknown input"):
            a.form1120sk2({}, {"part2": data["part2"], "bogus": 1})


class Form8865Tests(unittest.TestCase):
    def test_part2_differs_from_1065_and_k3(self):
        items = [{"line": "5", "column": "a", "amount": "100.00"},
                 {"line": "1", "column": "a", "amount": "1000.00", "country": "US"}]
        out = p.part2(items)
        self.assertEqual(out["lines"]["24"]["total"]["g"], D("1100.00"))
        self.assertEqual(out["lines"]["55"]["total"]["g"], D("1100.00"))
        self.assertNotIn("rows", out["lines"]["5"])
        for line in ("9", "19", "21", "22", "23"):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, "reserved"):
                p.part2([{"line": line, "column": "a", "amount": "1.00" if line != "9" else "1.00",
                          "country": "US"}])
        with self.assertRaisesRegex(ValueError, "takes no country"):
            p.part2([{"line": "5", "column": "a", "amount": "1.00", "country": "US"}])
        split = p.part2_k3(items, HALF)
        self.assertEqual(split["k3"]["A"]["lines"]["24"]["total"]["g"], D("550.00"))
        self.assertEqual(split["k3"]["B"]["lines"]["55"]["total"]["g"], D("550.00"))

    def test_section2_allows_signed_line2(self):
        out = p.part3_section2(**s2_columns(**{"2": "-10.00"}), reviewed=True)
        self.assertEqual(out["columns"]["a"]["6a"], D("80.00"))
        self.assertEqual(out["total"]["6a"], D("480.00"))
        with self.assertRaisesRegex(ValueError, "more than line 6a"):
            p.part3_section2(**s2_columns(**{"6b": "91.00"}), reviewed=True)

    def test_section3_fdii_factors_and_k3(self):
        columns = {c: {"1": "10.00", "2": "5.00", "3": "1.00", "4": "2.00"}
                   for c in ("a", "b", "c", "d", "e")}
        out = p.part3_section3(columns=columns, reviewed=True)
        self.assertEqual(out["columns"]["a"]["1"], D("10.00"))
        self.assertEqual(out["total"]["1"], D("50.00"))
        split = p.part3_section3_k3({"columns": columns}, HALF)
        self.assertEqual(split["k3"]["A"]["total"]["1"], D("25.00"))

    def test_section4_taxes_and_k3(self):
        q = {"method": "accrued",
             "line1": [{"country": "AA", "type": "WHTP", "amounts": cells(e_partner="100.00")}],
             "line2": {"C": cells(e_partner="-10.00")}, "line3": []}
        out = p.part3_section4(q)
        self.assertEqual((out["method"], out["line1"]["total"]["g"], out["line2"]["total"]["g"]),
                         ("accrued", D("100.00"), D("-10.00")))
        split = p.part3_section4_k3(q, HALF)
        self.assertEqual(split["k3"]["B"]["line1"]["total"]["g"], D("50.00"))
        with self.assertRaisesRegex(ValueError, "reserved"):
            p.part3_section4({"method": "paid",
                              "line1": [{"country": "AA", "type": "WHTD", "amounts": cells(e_partner="1.00")}],
                              "line2": {"B": cells(e_partner="-1.00")}})

    def test_section5_other_tax_info(self):
        lines = {k: {c: "1.00" for c in "abcdefg"} for k in ("1", "2")}
        out = p.part3_section5(lines=lines, reviewed=True)
        self.assertEqual(out["lines"]["1"]["h"], D("7.00"))
        split = p.part3_section5_k3({"lines": lines}, HALF)
        self.assertEqual(split["k3"]["A"]["lines"]["2"]["h"], D("3.50"))
        with self.assertRaisesRegex(ValueError, "reserved"):
            p.part3_section5(lines={**lines, "3": {c: "1.00" for c in "abcdefg"}}, reviewed=True)

    def test_part4_fdii_arithmetic_and_corporate_only_k3(self):
        p4 = part4_lines()
        s1 = p.part4_section1(lines=p4["section1"]["lines"], reviewed=True)
        s2 = p.part4_section2(lines=p4["section2"]["lines"], reviewed=True)
        s3 = p.part4_section3(lines=p4["section3"]["lines"], reviewed=True)
        self.assertEqual((s1["1"], s1["3a"]), (D("100.00"), D("20.00")))
        self.assertEqual(s2["9"]["d"], D("60.00"))
        self.assertEqual(s2["12"], {"d": D("5.00")})
        self.assertEqual(s3["14F"], {"a": D("7.00"), "b": D("7.00"), "c": D("7.00")})
        data = {"part4": p4}
        options = {"partner_kinds": {"A": "domestic_corporation", "B": "individual"},
                   "partner_qbai_specific": {"A": "0.00"}}
        out = p.build_k3(data, shares=HALF, reviewed=True, options=options)
        self.assertEqual(out["k3"]["A"]["part4"]["1"], D("50.00"))
        self.assertNotIn("part4", out["k3"]["B"])
        self.assertEqual(out["k3"]["A"]["part4"]["14F"]["a"], D("7.00"))
        with self.assertRaisesRegex(ValueError, "partner_kinds"):
            p.build_k3(data, shares=HALF, reviewed=True)
        with self.assertRaisesRegex(ValueError, "not built"):
            p.build_k3(data, shares=HALF, reviewed=True,
                       options={"partner_kinds": {"A": "partnership_with_corporate_partner",
                                                  "B": "individual"},
                                "partner_qbai_specific": {"A": "0.00"}})
        with self.assertRaisesRegex(ValueError, "must be 0.00"):
            p.build_k3(data, shares=HALF, reviewed=True,
                       options={"partner_kinds": {"A": "domestic_corporation", "B": "individual"},
                                "partner_qbai_specific": {"A": "1.00"}})
        with self.assertRaisesRegex(ValueError, "14F"):
            bad = part4_lines()
            bad["section3"]["lines"]["14E"]["a"] = "100.00"
            p.part4_section3(lines=bad["section3"]["lines"], reviewed=True)

    def test_part5_part6_part7_k3_shares(self):
        split5 = p.part5_distributions_k3([dist_row()], HALF, reviewed=True,
                                          pfic_as_to_partner={"A": True, "B": False})
        self.assertEqual((split5["k3"]["A"]["ordinary_dividends"], split5["k3"]["B"]["qualified_dividends"]),
                         (D("440.00"), D("440.00")))
        split6 = p.part6_inclusions_k3(**inc_input(), shares=HALF, reviewed=True)
        self.assertEqual(split6["k3"]["A"]["line1_total"]["g"], D("50.00"))
        split7 = p.part7_pfic_k3([pfic_row()], HALF, reviewed=True)
        self.assertEqual(split7["k3"]["A"]["rows"][0]["section2"]["o"], D("50.00"))

    def test_part8_beat_arithmetic_and_partner_exceptions(self):
        out = p.part8_beat(beat_section1(), beat_section2(), reviewed=True)
        self.assertEqual(out["section1"]["1"], {"a": D("100.00"), "b": D("40.00"), "c": D("60.00")})
        self.assertEqual(out["section1"]["5"], {"a": D("10.00"), "b": D("20.00"), "c": D("30.00")})
        self.assertEqual(out["section2"]["19"], {"c": D("30.00")})
        bad = beat_section2()
        bad["17"] = {"a": "1.00", "b": "0.00", "c": "5.00"}
        with self.assertRaisesRegex(ValueError, "column \\(c\\) amount only"):
            p.part8_beat(beat_section1(), bad, reviewed=True)
        bad = beat_section1()
        bad["1"] = {"a": "10.00", "b": "20.00"}
        with self.assertRaisesRegex(ValueError, "more than column"):
            p.part8_beat(bad, beat_section2(), reviewed=True)
        bad = beat_section2()
        bad["19"] = {"a": "1.00", "b": "0.00", "c": "0.00"}
        with self.assertRaisesRegex(ValueError, "figured for column \\(c\\) only"):
            p.part8_beat(beat_section1(), bad, reviewed=True)
        info = {"A": {"kind": "corporation", "small": False},
                "B": {"kind": "individual", "small": True},
                "C": {"kind": "ric", "small": False}}
        third_rows = beat_section2()
        for key in p._BEAT_ROWS:
            third_rows[key]["c"] = "3.00"
        third_rows["17"]["c"] = "6.00"
        third_rows["18"]["c"] = "3.00"
        k3 = p.part8_beat_k3(beat_section1(), third_rows, THIRDS, partner_info=info, reviewed=True)
        self.assertNotIn("B", k3["k3"])
        self.assertNotIn("section2", k3["k3"]["C"])
        self.assertEqual(sorted(k3["k3"]["C"]["section1"]), ["1", "2", "3", "4"])
        self.assertEqual(k3["k3"]["A"]["section1"]["1"]["c"], D("20.00"))
        self.assertEqual(k3["k3"]["A"]["section2"]["19"]["c"], D("9.00"))
        with self.assertRaisesRegex(ValueError, "partner_info"):
            p.part8_beat_k3(beat_section1(), beat_section2(), THIRDS, partner_info=None, reviewed=True)

    def test_full_8865_k3_and_adapter(self):
        data = full_8865_data()
        k2 = p.build_k2(data, reviewed=True)
        self.assertEqual(k2["part2"]["lines"]["24"]["total"]["g"], D("1100.00"))
        self.assertEqual(k2["part8"]["section2"]["19"]["c"], D("30.00"))
        options = {"pfic_as_to_partner": {"A": True, "B": False},
                   "partner_kinds": {"A": "domestic_corporation", "B": "individual"},
                   "partner_qbai_specific": {"A": "0.00"},
                   "partner_info": {"A": {"kind": "corporation", "small": False},
                                    "B": {"kind": "individual", "small": True}}}
        k3 = p.build_k3(data, shares=HALF, reviewed=True, options=options)
        self.assertEqual(k3["k3"]["A"]["part2"]["lines"]["24"]["total"]["g"], D("550.00"))
        self.assertEqual(k3["k3"]["A"]["part4"]["1"], D("50.00"))
        self.assertEqual(k3["k3"]["A"]["part8"]["section2"]["19"]["c"], D("15.00"))
        self.assertIsNone(k3["k3"]["B"]["part8"])
        # Adapter: JSON text for shares/options and named page-9 lines merged into part4.section1.
        lines = dict(part4_lines()["section1"]["lines"])
        lines.pop("2a")          # supplied by the named page-10 screen line instead
        entries = {line: part4_lines()["section1"]["lines"][line] for line in a.P4_ENTRY_LINES}
        result = a.form8865sk3(entries, {"part2": data["part2"], "part3": data["part3"],
                                         "part4": {"section1": {"lines": lines},
                                                   "section2": part4_lines()["section2"],
                                                   "section3": part4_lines()["section3"]},
                                         "part5": data["part5"], "part6": data["part6"],
                                         "part7": data["part7"], "part8": data["part8"],
                                         "shares": HALF, "options": json.dumps(options)})
        self.assertEqual(result["k2"]["part8"]["section2"]["19"]["c"], D("30.00"))
        self.assertEqual(result["k2"]["part4"]["section1"]["1"], D("100.00"))
        self.assertEqual(result["k2"]["part4"]["section1"]["2a"], D("0.00"))
        self.assertEqual(result["k3"]["A"]["part4"]["1"], D("50.00"))
        with self.assertRaisesRegex(ValueError, "partner_kinds"):
            a.form8865sk3({}, {"part4": {"section1": {"lines": part4_lines()["section1"]["lines"]}},
                               "shares": HALF})
        res2 = a.form8865sk2({}, {"part2": data["part2"]})
        self.assertEqual(res2["part2"]["lines"]["24"]["total"]["g"], D("1100.00"))


if __name__ == "__main__":
    unittest.main()
