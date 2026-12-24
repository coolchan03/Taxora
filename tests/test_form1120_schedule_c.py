"""2025 Form 1120 Schedule C, restricted domestic DRD cases, hand-calculated."""
from hashlib import sha256
import unittest
from decimal import Decimal as D
from urllib.parse import urlsplit

from taxora.form1120_schedule_c import FORM_SOURCE, INSTRUCTIONS_SOURCE, compute
from taxora.reference_files import reference_path


def workpaper():
    return {"dividends": [
        {"line": "1", "amount": "100000.00", "ownership_percent": "10",
         "holding_period_met": True, "source_id": "domestic-10", "qualification": None,
         "consolidated_return_member": False, "reviewed": True},
        {"line": "2", "amount": "100000.00", "ownership_percent": "25",
         "holding_period_met": True, "source_id": "domestic-25", "qualification": None,
         "consolidated_return_member": False, "reviewed": True}],
        "section1059_addback": "0.00", "capital_loss_carryback_addback": "0.00",
        "reviewed": True}


class Form1120ScheduleCTests(unittest.TestCase):
    def test_source_pins_and_dividends_received_deduction_hand_case(self):
        for source in (FORM_SOURCE, INSTRUCTIONS_SOURCE):
            self.assertEqual(sha256(reference_path("federal", "irs", "2025", urlsplit(source.url).path.rsplit("/", 1)[-1])
                                    .read_bytes()).hexdigest(), source.sha256)
        result = compute(workpaper=workpaper(), line28="500000.00", line4_dividends="200000.00")
        # Line 1: 100,000 x 50%; line 2: 100,000 x 65%; total line 9/24 = 115,000.
        self.assertEqual((result["line1c"], result["line2c"], result["line9"], result["line23"], result["line24"]),
                         (50000, 65000, 115000, 200000, 115000))
        self.assertEqual(result["worksheet"][29], 115000)
        self.assertTrue(result["section246b_limitation_applies"])

    def test_taxable_income_limit_reduces_drds_by_class(self):
        data = workpaper()
        data["dividends"] = [data["dividends"][0]]
        data["dividends"][0]["amount"] = "50000.00"
        result = compute(workpaper=data, line28="40000.00", line4_dividends="50000.00")
        # Schedule C worksheet line 19 caps the 50% category at half of taxable income.
        self.assertEqual(result["line9"], 20000)
        self.assertEqual(result["worksheet"][29], 20000)

    def test_public_utility_preferred_dividend_lines_4_and_5(self):
        data = workpaper()
        data["dividends"] = [
            {"line": "4", "amount": "1000.00", "ownership_percent": "10",
             "holding_period_met": True, "source_id": "utility-under-20",
             "qualification": "section244_eligible_public_utility_preferred",
             "consolidated_return_member": False, "reviewed": True},
            {"line": "5", "amount": "1000.00", "ownership_percent": "25",
             "holding_period_met": True, "source_id": "utility-20-plus",
             "qualification": "section244_eligible_public_utility_preferred",
             "consolidated_return_member": False, "reviewed": True},
        ]
        result = compute(workpaper=data, line28="100000.00", line4_dividends="2000.00")
        self.assertEqual((result["line4c"], result["line5c"], result["line9"], result["line24"]),
                         (233, 267, 500, 500))
        self.assertEqual((result["worksheet"][5], result["worksheet"][16], result["worksheet"][19]),
                         (267, 1000, 233))

    def test_public_utility_lines_require_qualification_and_ownership_class(self):
        data = workpaper()
        row = {"line": "4", "amount": "1000", "ownership_percent": "20",
               "holding_period_met": True, "source_id": "utility", "qualification": None,
               "consolidated_return_member": False, "reviewed": True}
        data["dividends"] = [row]
        with self.assertRaisesRegex(ValueError, "line 4 requires"):
            compute(workpaper=data, line28="10000", line4_dividends="1000")

    def test_us_source_foreign_dividend_lines_6_and_7(self):
        data = workpaper()
        qualification = "section245a_eligible_us_source_foreign_dividend"
        data["dividends"] = [
            {"line": "6", "amount": "1000.00", "ownership_percent": "10",
             "holding_period_met": True, "source_id": "foreign-10", "qualification": qualification,
             "consolidated_return_member": False, "reviewed": True},
            {"line": "7", "amount": "1000.00", "ownership_percent": "25",
             "holding_period_met": True, "source_id": "foreign-25", "qualification": qualification,
             "consolidated_return_member": False, "reviewed": True},
        ]
        result = compute(workpaper=data, line28="100000.00", line4_dividends="2000.00")
        self.assertEqual((result["line6c"], result["line7c"], result["line9"], result["line24"]),
                         (500, 650, 1150, 1150))
        self.assertEqual((result["worksheet"][5], result["worksheet"][16], result["worksheet"][19]),
                         (650, 1000, 500))

    def test_foreign_dividend_classification_enforces_section_245_ownership(self):
        data = workpaper()
        data["dividends"] = [{"line": "6", "amount": "1000", "ownership_percent": "9.99",
                              "holding_period_met": True, "source_id": "foreign-under-10",
                              "qualification": "section245a_eligible_us_source_foreign_dividend",
                              "consolidated_return_member": False, "reviewed": True}]
        with self.assertRaisesRegex(ValueError, "line 6 requires"):
            compute(workpaper=data, line28="10000", line4_dividends="1000")

    def test_wholly_owned_foreign_subsidiary_dividend_line_8(self):
        data = workpaper()
        data["dividends"] = [{"line": "8", "amount": "1000.00", "ownership_percent": "100",
                              "holding_period_met": True, "source_id": "foreign-wholly-owned",
                              "qualification": "section245b_eligible_wholly_owned_subsidiary",
                              "consolidated_return_member": False, "reviewed": True}]
        result = compute(workpaper=data, line28="100000.00", line4_dividends="1000.00")
        self.assertEqual((result["line8a"], result["line8c"], result["line9"], result["line24"]),
                         (1000, 1000, 1000, 1000))
        self.assertEqual((result["worksheet"][5], result["worksheet"][16]), (1000, 1000))
        data["dividends"][0]["ownership_percent"] = "99.99"
        with self.assertRaisesRegex(ValueError, "line 8 requires"):
            compute(workpaper=data, line28="100000.00", line4_dividends="1000.00")

    def test_specified_foreign_source_dividend_line_13(self):
        data = workpaper()
        data["dividends"] = [{"line": "13", "amount": "1000.00", "ownership_percent": "10",
                              "holding_period_met": True, "source_id": "foreign-245a",
                              "qualification": "section245a_eligible_specified_10pct_foreign_dividend",
                              "consolidated_return_member": False, "reviewed": True}]
        result = compute(workpaper=data, line28="10000.00", line4_dividends="1000.00")
        self.assertEqual((result["line13a"], result["line13c"], result["worksheet"][2],
                          result["line9"], result["line24"]), (1000, 1000, 1000, 0, 1000))
        data["dividends"][0]["ownership_percent"] = "9.99"
        with self.assertRaisesRegex(ValueError, "line 13 requires"):
            compute(workpaper=data, line28="10000.00", line4_dividends="1000.00")

    def test_qualifying_fsc_foreign_trade_dividend_line_12(self):
        data = workpaper()
        data["dividends"] = [{"line": "12", "amount": "1000.00", "ownership_percent": "100",
                              "holding_period_met": True, "source_id": "fsc-trade-income",
                              "qualification": "section245c1a_eligible_fsc_foreign_trade_dividend",
                              "consolidated_return_member": False, "reviewed": True}]
        result = compute(workpaper=data, line28="10000.00", line4_dividends="1000.00")
        self.assertEqual((result["line12a"], result["line12c"], result["worksheet"][2],
                          result["line9"], result["line24"]), (1000, 1000, 1000, 0, 1000))
        data["dividends"][0]["qualification"] = None
        with self.assertRaisesRegex(ValueError, "line 12 requires"):
            compute(workpaper=data, line28="10000.00", line4_dividends="1000.00")

    def test_nol_created_by_dividends_deduction_uses_full_drd(self):
        data = workpaper()
        data["dividends"] = [data["dividends"][1]]
        result = compute(workpaper=data, line28="40000.00", line4_dividends="100000.00")
        self.assertEqual(result["line9"], 65000)
        self.assertFalse(result["section246b_limitation_applies"])
        self.assertIsNone(result["worksheet"])

    def test_nol_carryover_deduction_leaves_the_limit_alone(self):
        # Worksheet line 1 is page 1 line 28 (before line 29a), and the NOL-year exception looks at this
        # year's own loss, so a 150,000 NOL carryover deduction gives the same lines as none.
        plain = compute(workpaper=workpaper(), line28="200000.00", line4_dividends="200000.00")
        with_nol = compute(workpaper=workpaper(), line28="200000.00", line4_dividends="200000.00",
                           nol_deduction="150000.00")
        self.assertEqual((with_nol["line9"], with_nol["worksheet"]), (plain["line9"], plain["worksheet"]))
        self.assertTrue(with_nol["section246b_limitation_applies"])

    def test_schedule_c_adjusts_limit_base_for_section1059_and_capital_loss_carryback(self):
        data = workpaper()
        data["dividends"] = [data["dividends"][0]]
        data["dividends"][0]["amount"] = "50000.00"
        data["section1059_addback"] = "5000.00"
        data["capital_loss_carryback_addback"] = "5000.00"
        result = compute(workpaper=data, line28="30000.00", line4_dividends="50000.00")
        self.assertEqual(result["worksheet"][1], 40000)
        self.assertEqual(result["line9"], 20000)

    def test_twenty_percent_dividend_with_equal_base_has_no_zero_division(self):
        data = workpaper()
        data["dividends"] = [data["dividends"][1]]
        result = compute(workpaper=data, line28="100000.00", line4_dividends="100000.00")
        self.assertEqual(result["line9"], 65000)
        self.assertEqual(result["worksheet"][29], 65000)

    def test_sbic_and_affiliated_group_100_percent_deductions_enter_worksheet_line2(self):
        data = workpaper()
        data["dividends"] = [
            {"line": "10", "amount": "10000.00", "ownership_percent": "0",
             "holding_period_met": True, "source_id": "sbic", "qualification": "sbic_federal_licensee",
             "consolidated_return_member": False, "reviewed": True},
            {"line": "11", "amount": "20000.00", "ownership_percent": "85",
             "holding_period_met": True, "source_id": "affiliate",
             "qualification": "section243b_qualified", "consolidated_return_member": False,
             "reviewed": True}]
        result = compute(workpaper=data, line28="200000.00", line4_dividends="30000.00")
        self.assertEqual(result["worksheet"][2], 30000)
        self.assertEqual(result["line9"], 0)
        self.assertEqual(result["line24"], 30000)
        self.assertEqual((result["line10c"], result["line11c"]), (10000, 20000))

    def test_section250_deduction_enters_worksheet_line6_and_is_limited_on_line22(self):
        data = workpaper()
        data["dividends"] = []
        result = compute(workpaper=data, line28="100000.00", line4_dividends="0.00",
                         section250_deduction="100000.00")
        self.assertEqual((result["worksheet"][6], result["worksheet"][30], result["line22"], result["line24"]),
                         (100000, 50000, 50000, 50000))

    def test_rejects_unattested_sbic_and_consolidated_affiliated_dividends(self):
        data = workpaper()
        data["dividends"] = [{"line": "10", "amount": "1000", "ownership_percent": "0",
                              "holding_period_met": True, "source_id": "sbic", "qualification": None,
                              "consolidated_return_member": False, "reviewed": True}]
        with self.assertRaisesRegex(ValueError, "federal SBIC licensee"):
            compute(workpaper=data, line28="10000", line4_dividends="1000")
        data["dividends"][0] = {"line": "11", "amount": "1000", "ownership_percent": "85",
                               "holding_period_met": True, "source_id": "affiliate",
                               "qualification": "section243b_qualified", "consolidated_return_member": True,
                               "reviewed": True}
        with self.assertRaisesRegex(ValueError, "line 11"):
            compute(workpaper=data, line28="10000", line4_dividends="1000")

    def test_requires_holding_period_unique_sources_and_exact_return_tie(self):
        data = workpaper()
        data["dividends"][0]["holding_period_met"] = False
        with self.assertRaisesRegex(ValueError, "holding-period"):
            compute(workpaper=data, line28="500000", line4_dividends="200000")
        data = workpaper()
        data["dividends"][1]["source_id"] = "domestic-10"
        with self.assertRaisesRegex(ValueError, "unique"):
            compute(workpaper=data, line28="500000", line4_dividends="200000")
        with self.assertRaisesRegex(ValueError, "line 23 dividends"):
            compute(workpaper=workpaper(), line28="500000", line4_dividends="199999")

    def test_refuses_unsupported_categories_and_wrong_ownership_ranges(self):
        data = workpaper()
        data["dividends"][0]["line"] = "9"
        with self.assertRaisesRegex(ValueError, "Only Schedule C"):
            compute(workpaper=data, line28="500000", line4_dividends="200000")
        data = workpaper()
        data["dividends"][0]["ownership_percent"] = "20"
        with self.assertRaisesRegex(ValueError, "less than 20%"):
            compute(workpaper=data, line28="500000", line4_dividends="200000")



def debt_financed(source_id, ownership, aip, interest, amount="100000.00", payer="domestic"):
    return {"line": "3", "amount": amount, "ownership_percent": ownership, "holding_period_met": True,
            "source_id": source_id, "qualification": "section246a_debt_financed_portfolio_stock",
            "consolidated_return_member": False, "reviewed": True,
            "debt_financed": {"average_indebtedness_percent": aip, "allocable_interest": interest,
                              "payer": payer}}


class Line3DebtFinancedTests(unittest.TestCase):
    def test_foreign_payer_remainder_on_line_14(self):
        # A 25%-owned foreign corporation pays 100,000, 60% U.S.-source: 60,000 on line 3 (65% x (100% - 50%)
        # = 19,500), 40,000 on line 14 with no deduction; line 23 = 100,000 = page 1 line 4.
        rows = [debt_financed("f", "25", "50", "999999", amount="60000.00", payer="foreign_245a"),
                {"line": "14", "amount": "40000.00", "ownership_percent": "25", "holding_period_met": True,
                 "source_id": "f-foreign", "qualification": "line14_no_deduction",
                 "consolidated_return_member": False, "reviewed": True,
                 "provision": "foreign-source portion; section 245(a) allows only the U.S.-source portion"}]
        r = compute(workpaper=self.wp(rows), line28="1000000.00", line4_dividends="100000.00")
        self.assertEqual((r["line3c"], r["line14a"], r["line23"], r["line9"]),
                         (D("19500.00"), D("40000.00"), D("100000.00"), D("19500.00")))
        self.assertEqual(r["line14_statement"][0]["amount"], D("40000.00"))

    """Section 246A (law.cornell.edu, 26 U.S.C. 246A(a) and (e)); i1120 2025 line 3 and the Worksheet for
    Schedule C, Lines 9 and 22 (lines 5, 16 and 19 take the line 3 parts by ownership)."""

    def wp(self, rows):
        return {"dividends": rows, "section1059_addback": "0.00", "capital_loss_carryback_addback": "0.00",
                "reviewed": True}

    def test_percentage_and_interest_cap(self):
        # 10%-owned, 40% average indebtedness: 50% x 60% of 100,000 = 30,000 (reduction 20,000 under the
        # 50,000 of interest). 25%-owned, 60%: 65% x 40% = 26,000, but the 39,000 reduction is capped at
        # the 10,000 of allocable interest, so 55,000. Line 3 column (c) = 85,000.
        r = compute(workpaper=self.wp([debt_financed("a", "10", "40", "50000"),
                                       debt_financed("b", "25", "60", "10000")]),
                    line28="1000000.00", line4_dividends="200000.00")
        self.assertEqual((r["line3a"], r["line3c"], r["line9"]),
                         (D("200000.00"), D("85000.00"), D("85000.00")))
        self.assertEqual([x["deduction"] for x in r["line3_statement"]], [D("30000.00"), D("55000.00")])

    def test_taxable_income_limit_splits_line_3_by_ownership(self):
        # Line 3: 30,000 (10%-owned) and 26,000 (25%-owned). Worksheet: line 1 150,000; line 4 97,500;
        # line 5 26,000 (under line 4, kept); line 16 100,000; line 17 50,000; line 18 25,000; line 19
        # 30,000; line 20 30,000 is over line 18, so line 25 = 30,000 - 5,000 = 25,000. Line 9 = 51,000.
        r = compute(workpaper=self.wp([debt_financed("a", "10", "40", "999999"),
                                       debt_financed("b", "25", "60", "999999")]),
                    line28="150000.00", line4_dividends="200000.00")
        w = r["worksheet"]
        self.assertEqual((w[5], w[16], w[19], w[25], r["line9"]),
                         (D("26000.00"), D("100000.00"), D("30000.00"), D("25000.00"), D("51000.00")))

    def test_refusals(self):
        bad = [debt_financed("a", "50", "40", "1"), debt_financed("a", "10", "0", "1"),
               dict(debt_financed("a", "10", "40", "1"), qualification=None)]
        missing = debt_financed("a", "10", "40", "1")
        del missing["debt_financed"]
        bad.append(debt_financed("a", "5", "40", "1", payer="foreign_245a"))
        for row in bad + [missing]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                compute(workpaper=self.wp([row]), line28="1000000.00", line4_dividends="100000.00")


if __name__ == "__main__":
    unittest.main()


def inclusion(line, qualification, amount, holding=False):
    return {"line": line, "amount": amount, "ownership_percent": "0", "holding_period_met": holding,
            "source_id": f"inc-{line}", "qualification": qualification, "consolidated_return_member": False,
            "reviewed": True}


class Lines16To21Tests(unittest.TestCase):
    """f1120--2025 Schedule C lines 16a-21; i1120--2025 lines 16a-20 column (a) and line 21 column (c)."""

    def test_inclusions_and_section_247(self):
        # Lines 1-2 as in the first case (line 9 = 115,000); 16a 30,000 at 100%; 17 GILTI 50,000;
        # 18 gross-up 10,000; 20 other 5,000. Line 23 = 295,000; line 24 before 21 = 145,000.
        # Line 21: 40% x the smaller of 100,000 paid or 500,000 - 145,000 = 40,000; line 24 = 185,000.
        data = workpaper()
        data["dividends"] += [inclusion("16a", "section964e4_subpart_f_245a", "30000.00", holding=True),
                              inclusion("17", "section951a_gilti", "50000.00"),
                              inclusion("18", "section78_gross_up", "10000.00"),
                              inclusion("20", "other_dividend", "5000.00")]
        r = compute(workpaper=data, line28="500000.00", line4_dividends="295000.00",
                    section247={"preferred_dividends_paid": "100000", "public_utility": True, "reviewed": True})
        self.assertEqual((r["line16aa"], r["line16ac"], r["line17a"], r["line18a"], r["line20a"]),
                         (D("30000.00"), D("30000.00"), D("50000.00"), D("10000.00"), D("5000.00")))
        self.assertEqual((r["line9"], r["line21"], r["line23"], r["line24"]),
                         (D("115000.00"), D("40000.00"), D("295000.00"), D("185000.00")))

    def test_section_247_taxable_income_limit_and_nol_year(self):
        data = workpaper()
        data["dividends"] = [inclusion("20", "other_dividend", "5000.00")]
        r = compute(workpaper=data, line28="120000.00", line4_dividends="5000.00",
                    section247={"preferred_dividends_paid": "200000", "public_utility": True, "reviewed": True})
        self.assertEqual((r["line21"], r["line24"]), (D("48000.00"), D("48000.00")))  # 40% x 120,000
        # NOL year: no taxable-income limit (section 247(a)(1)(B)): 40% x 50,000.
        r = compute(workpaper=data, line28="-10000.00", line4_dividends="5000.00",
                    section247={"preferred_dividends_paid": "50000", "public_utility": True, "reviewed": True})
        self.assertEqual(r["line21"], D("20000.00"))
        data["section247"] = {"preferred_dividends_paid": "50000", "public_utility": True, "reviewed": True}
        self.assertEqual(compute(workpaper=data, line28="-10000.00", line4_dividends="5000.00")["line21"],
                         D("20000.00"))  # the workpaper may carry it, as form1120_chain passes only the workpaper

    def test_section_247_keeps_the_limit_when_an_nol_carryover_offsets_income(self):
        # Line 28 = 100,000 fully offset by a 100,000 NOL carryover: not a year in which an NOL occurs, so
        # the taxable-income limit holds and line 21 = 40% x 0 = 0. Line 28 = 0 likewise gives 0.
        data = workpaper()
        data["dividends"] = [inclusion("20", "other_dividend", "5000.00")]
        s247 = {"preferred_dividends_paid": "10000", "public_utility": True, "reviewed": True}
        self.assertEqual(compute(workpaper=data, line28="100000.00", line4_dividends="5000.00",
                                 nol_deduction="100000.00", section247=s247)["line21"], D("0.00"))
        self.assertEqual(compute(workpaper=data, line28="0.00", line4_dividends="5000.00",
                                 section247=s247)["line21"], D("0.00"))

    def test_refusals(self):
        for row in (inclusion("17", "other_dividend", "1.00"), inclusion("16a", None, "1.00", holding=True),
                    inclusion("16a", "section964e4_subpart_f_245a", "1.00", holding=False),
                    inclusion("15", None, "1.00")):
            data = workpaper()
            data["dividends"] = [row]
            with self.subTest(row=row), self.assertRaises(Exception):
                compute(workpaper=data, line28="1000.00", line4_dividends="1.00")
        data = workpaper()
        data["dividends"] = [inclusion("20", "other_dividend", "1.00")]
        with self.assertRaises(Exception):
            compute(workpaper=data, line28="1000.00", line4_dividends="1.00",
                    section247={"preferred_dividends_paid": "1", "public_utility": False, "reviewed": True})
