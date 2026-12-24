"""Form 1120-S page 1 lines 2, 7 and 14 from Form 1125-A, Form 1125-E and Form 4562, and the
section 179 deduction on Schedule K line 11 (2025 i1120s lines 2, 7, 14 and Schedule K line 11;
Form 1125-E Rev. 10-2016 and its instructions). Synthetic amounts except where noted."""
import copy
import unittest
from decimal import Decimal as D

from taxora import form1120s_sources
from taxora.diagnostics import DiagnosticError
from taxora.form1125e import compute as form1125e, total_receipts_1120s
from taxora.individual_payroll import WorkpaperError
from tests.test_form1120s_return import ats5, rebuild

FORM_4562 = {"reviewed": True,
             "section179": {"eligible": {"Mill": "5000"}, "active_income": "100000", "carryover": "0",
                            "confirmed": True},
             "assets": [{"id": "Truck", "placed": "2025-07-01", "years": 5, "basis": "10000",
                         "treatment": "ineligible"},
                        {"id": "Mill", "placed": "2025-08-01", "years": 7, "basis": "20000",
                         "treatment": "ineligible"}]}


def officer(**changes):
    row = {"name": "Pat Officer", "ssn": "1234", "percent_time": "100", "percent_common": "60",
           "percent_preferred": "0", "compensation": "80000"}
    row.update(changes)
    return row


class Form1125E(unittest.TestCase):
    def test_lines_2_to_4(self):
        # Line 2 = 80,000 + 45,000.50 = 125,000.50; line 3 = 5,000 in cost of goods sold;
        # line 4 = 120,000.50.
        r = form1125e({"officers": [officer(), officer(name="Lee Officer", ssn="000-00-0002",
                                                       percent_common="40", compensation="45000.50")],
                       "claimed_elsewhere": "5000"})
        self.assertEqual((r["2"], r["3"], r["4"]), (D("125000.50"), D("5000.00"), D("120000.50")))

    def test_refusals(self):
        for rows, line3, message in (([], "0", "at least one"), ([officer(ssn=" ")], "0", "column \\(b\\)"),
                                     ([officer(percent_common="101")], "0", "from 0 to 100"),
                                     ([officer(compensation="-1")], "0", "negative"),
                                     ([officer()], "90000", "line 2 total")):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                form1125e({"officers": rows, "claimed_elsewhere": line3})

    def test_total_receipts(self):
        # 2025 i1120s line 7: 1a 400,000 + line 4 -2,000 + line 5 1,000 + K 3a 50,000 + K 4 1,500
        # + K 7 gain 60,000 + K 9 loss (not added) = 510,500.
        total = total_receipts_1120s(page1_1a="400000", page1_4="-2000", page1_5="1000",
                                     schedule_k={"3a": "50000", "4": "1500", "7": "60000", "9": "-8000"})
        self.assertEqual(total, D("510500.00"))


class Sources(unittest.TestCase):
    def test_4562_line14_leaves_out_section_179(self):
        # Truck: 5-year half-year 20% of 10,000 = 2,000. Mill: 20,000 less 5,000 section 179 =
        # 15,000 x 14.29% = 2,143.50. Form 4562 line 22 = 5,000 + 2,000 + 2,143.50 = 9,143.50;
        # page 1 line 14 = 9,143.50 - 5,000 = 4,143.50 (i1120s line 14).
        page, detail = form1120s_sources.apply({}, {"form_4562": FORM_4562})
        self.assertEqual(page["depreciation"], "4143.50")
        self.assertEqual((detail["form_4562"]["12"], detail["form_4562"]["22"]), (D("5000.00"), D("9143.50")))

    def test_4562_for_2024(self):
        # The same assets placed in service in 2024: first-year 20% and 14.29% again, so page 1 line 14 is
        # 4,143.50 for 2024 (2024 section 179 limits). A 2023 sedan in its second 2024 year adds Part V
        # line 28 of 9,600 (32% x 30,000, under the 2024 $19,500 limit): line 14 = 13,743.50.
        from tests.test_year_2024_depreciation import later
        given = {**FORM_4562, "assets": [dict(a, placed=a["placed"].replace("2025", "2024")) for a in FORM_4562["assets"]]}
        page, _ = form1120s_sources.apply({}, {"form_4562": given}, tax_year=2024)
        self.assertEqual(page["depreciation"], "4143.50")
        page, detail = form1120s_sources.apply({}, {"form_4562": dict(given, listed_property={"placed_earlier": [later()]})},
                                               tax_year=2024)
        self.assertEqual((detail["form_4562"]["21"], page["depreciation"]), (D("9600.00"), "13743.50"))
        # Figured as 2025 instead, the 2024 assets would be prior-year assets, which need their convention.
        with self.assertRaisesRegex(DiagnosticError, "convention"):
            form1120s_sources.apply({}, {"form_4562": given})

    def test_4562_listed_property_line21(self):
        # Part V: a van placed in service in 2025, 100,000 cost at 60% business use, line 28 7,320.00
        # (tests/test_form4562_part_v.py). Line 21 = line 28; line 22 = 9,143.50 + 7,320 = 16,463.50;
        # page 1 line 14 = 16,463.50 - 5,000 = 11,463.50.
        van = dict(description="Van", placed_in_service="2025-03-01", business_investment_pct="60",
                   qualified_business_pct="60", cost="100000", passenger_automobile=True, recovery_years=5,
                   convention="half_year", section_179="0", special_allowance=None)
        given = dict(FORM_4562, listed_property={"placed_2025": [van]})
        page, detail = form1120s_sources.apply({}, {"form_4562": given})
        self.assertEqual(detail["form_4562"]["21"], D("7320.00"))
        self.assertEqual(page["depreciation"], "11463.50")
        # Section 179 of 1,000 on the van: Part V line 29 1,000 is Form 4562 line 7; line 8 = 5,000 + 1,000;
        # line 12 = 6,000 (business income 100,000), so page 1 line 14 leaves out all 6,000.
        page, detail = form1120s_sources.apply({}, {"form_4562": dict(FORM_4562, listed_property={
            "placed_2025": [dict(van, section_179="1000")]})})
        self.assertEqual(detail["form_4562"]["12"], D("6000.00"))
        self.assertEqual(detail["form_4562"]["22"] - detail["form_4562"]["page1_14"], D("6000.00"))
        with self.assertRaises(ValueError):   # section 179 on listed property needs the section 179 review
            form1120s_sources.apply({}, {"form_4562": {"reviewed": True, "assets": FORM_4562["assets"],
                                                        "listed_property": {"placed_2025": [dict(van, section_179="1000")]}}})

    def test_entered_line_refused(self):
        with self.assertRaisesRegex(ValueError, "don't enter it too"):
            form1120s_sources.apply({"depreciation": "1"}, {"form_4562": FORM_4562})


class InTheReturn(unittest.TestCase):
    def test_ats5_pages_from_1125a_and_1125e(self):
        # IRS ATS 1120-S scenario 5: Form 1125-A line 8 669,365 is page 1 line 2, Form 1125-E
        # line 4 34,973 is line 7, and total receipts 1,124,560 + 5,179 + 4,860 = 1,134,599.
        r = rebuild(ats5())
        self.assertEqual(r["sources"]["form_1125a"]["8"], D("669365"))
        self.assertEqual(r["sources"]["form_1125e"]["4"], D("34973"))
        self.assertEqual(r["total_receipts"], D("1134599"))
        self.assertEqual(r["page1"]["22"], D("87920"))

    def test_1125e_missing_is_open(self):
        q = ats5()
        del q["sources"]["form_1125e"]
        q["page1"]["compensation_officers"] = "34973"
        self.assertTrue(any("needs Form 1125-E" in i for i in rebuild(q)["open_items"]))

    def test_schedule_k_line_11_must_match_4562(self):
        # Scenario 5's Schedule K line 11 is 11,463; this Form 4562 gives 5,000 on line 12.
        q = ats5()
        q["sources"]["form_4562"] = copy.deepcopy(FORM_4562)
        q["page1"].pop("depreciation")
        q["page1"]["rents"] = "153730.50"   # 156,855 less the 3,124.50 more depreciation keeps line 22
        with self.assertRaisesRegex(WorkpaperError, "Form 4562 line 12"):
            rebuild(q)

    def test_schedule_k_line_11_matches_4562(self):
        # A 11,463 machine fully expensed under section 179: Form 4562 line 12 = 11,463 = Schedule K
        # line 11 as printed in scenario 5; line 22 = 11,463, page 1 line 14 = 0 (rents raised by the
        # 1,019 to keep line 22 at 87,920).
        q = ats5()
        q["sources"]["form_4562"] = {"reviewed": True,
                                     "section179": {"eligible": {"Press": "11463"}, "active_income": "87920",
                                                    "carryover": "0", "confirmed": True},
                                     "assets": [{"id": "Press", "placed": "2025-03-01", "years": 7,
                                                 "basis": "11463", "treatment": "ineligible"}]}
        q["page1"].pop("depreciation")
        q["page1"]["rents"] = "157874"
        r = rebuild(q)
        self.assertEqual((r["sources"]["form_4562"]["12"], r["sources"]["form_4562"]["page1_14"]),
                         (D("11463.00"), D("0.00")))
        self.assertEqual(r["schedule_k"]["11"], D("11463"))


if __name__ == "__main__":
    unittest.main()
