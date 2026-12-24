"""Form 1120-S (2025) return set from entered data.

The main case is IRS ATS test scenario 5 (Great Atomic Pyrotechnics & Design, Inc.,
ty25-f1120s-ats-scenario05-08012025.pdf, irs.gov/pub/irs-efile; IRS test data, not a real
taxpayer). Its page 1, Schedule K, line 18, Schedule M-1, Schedule L and K-1 figures are checked
as printed. K-1 amounts here are in cents; the scenario prints whole dollars, so its 1,788/1,787
split of box 2 is 1,787.50 each here (whole-dollar K-1 rounding for Form 1120-S is open).
"""
import copy
import unittest
from decimal import Decimal

from taxora.form1120s_m2_derive import SCOPE as M2_SCOPE
from taxora.form1120s_return import OTHER_LINES, build
from taxora.form1120s_schedules import L_ASSET_LINES, L_LIABILITY_EQUITY_LINES
from taxora.individual_payroll import WorkpaperError, digest
from taxora.scorp_allocation import ALL_LINES, SCHEMA, SCOPE

D = Decimal


def m(amount, source):
    return {"amount": amount, "source_id": source, "reviewed": True}


def period(a, b, holdings, source):
    return {"start": a, "end": b, "source_id": source, "reviewed": True,
            "outstanding_shares": sum(holdings.values()), "holdings": holdings}


def payment(i, owner, amount, when="2025-12-31"):
    return {"allocation_id": "dist-" + i, "source_id": "bank-" + i, "date": when, "owner_id": owner,
            "line": "16d", "amount": amount, "reviewed": True}


def workpaper(k, periods, owners, payments, line22):
    lines = {line: m("0.00", "k-" + line) for line in ALL_LINES}
    for line, amount in k.items():
        lines[line]["amount"] = amount
    return {"schema": SCHEMA, "tax_year": 2025, "client_id": "ats-5", "return_id": "1120s-2025",
            "revision_id": "r1", "scope": dict.fromkeys(SCOPE, True), "owner_ids": owners,
            "ownership_periods": periods, "schedule_k": lines, "page1_line22": m(line22, "page1-22"),
            "actual_payments": payments, "unhandled_items": []}


def balances(values):
    out = dict.fromkeys(L_ASSET_LINES + L_LIABILITY_EQUITY_LINES, "0")
    out.update(values)
    return out


def ats5():
    page1 = dict(
        gross_receipts="1124560", returns_allowances="0",
        gain_form_4797="5179", other_income="4860", salaries="100531",
        repairs="0", bad_debts="0", rents="156855", taxes_licenses="13685", interest="13220",
        depreciation="1019", depletion="0", advertising="4093", pension="0", employee_benefits="0",
        energy_efficient_buildings="0", other_deductions="52938",
        excess_net_passive_income_tax="0", schedule_d_tax="0", lifo_recapture_tax="0",
        other_line23c_taxes="0", estimated_payments="0", tax_deposited_7004="0", fuel_credit="0",
        elective_payment_3800="0", estimated_penalty="0",
        form4797_inputs={"part1": [], "line13": "5179"},
        other_income_inputs={"items": [{"description": "Miscellaneous Income", "income_type": "other",
                                        "source_reference": "ats5:attachment-1", "amount": "4860",
                                        "trade_or_business": True, "included_lines_1_to_4": False}]},
        other_deductions_inputs={"items": [{"description": "Other deductions per Attachment 2",
                                            "deduction_type": "other", "source_reference": "ats5:attachment-2",
                                            "amount": "52938", "allowable_trade_or_business": True,
                                            "reported_elsewhere": False}]},
        excess_net_passive_inputs={"accumulated_e_and_p_at_year_end": False, "gross_receipts": "1124560",
                                   "passive_investment_income": "0", "directly_connected_deductions": "0",
                                   "taxable_income": "0"},
    )
    w = workpaper({"1": "87920", "2": "3575", "11": "11463", "16a": "486", "16c": "486", "16d": "35987"},
                  [period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                  ["SH1", "SH5"], [payment("1", "SH1", "17993"), payment("2", "SH5", "17994")], "87920")
    return {
        "header": {"name": "Great Atomic Pyrotechnics & Design, Inc.", "ein": "00-0000006"},
        "page1": page1,
        "allocation": {"workpaper": w, "digest": digest(w)},
        "schedule_k_other_lines": dict.fromkeys(OTHER_LINES, "0"),
        "schedule_l": {
            "beginning": balances({"1": "37504", "2a": "73320", "9": "1000", "10a": "69032", "10b": "-18478",
                                   "14": "913", "16": "8891", "18": "9636", "20": "47957", "22": "1325",
                                   "23": "95482"}),
            "ending": balances({"1": "9214", "2a": "164008", "6": "277976", "10a": "69395", "10b": "-22583",
                                "16": "75087", "18": "251816", "20": "36947", "22": "1325", "23": "132835"}),
        },
        "schedule_m1": {"net_income_per_books": "89997", "income_k_not_books": "2885",
                        "depreciation_books_not_k": "0", "travel_entertainment_books_not_k": "486",
                        "income_books_not_k": "486", "deductions_k_not_books": "12850"},
        "schedule_m2": {"scope": dict.fromkeys(M2_SCOPE, True),
                        "beginning": {"a": "30238", "b": "0", "c": "0", "d": "0"},
                        "tax_exempt_related_expenses": "0",
                        "other_adjustments": [{"column": "a", "line": "3", "reviewed": True, "amount": "2800",
                                               "description": "Gain on Sale Sec 179 Assets"}]},
        "shareholders": {"SH1": {"name": "Mak A Desision", "tin": "000-00-0001"},
                         "SH5": {"name": "Issa Salesbury", "tin": "000-00-0005"}},
        # Scenario 5's Form 1125-A (lines 1 335,266 and 5 334,099; line 8 669,365) and Form 1125-E
        # (one officer, 34,973) feed page 1 lines 2 and 7; total receipts are over $500,000.
        "sources": {"form_1125a": {"line1": "335266", "line2": "0", "line3": "0", "line4": "0",
                                   "line5": "334099", "line7": "0"},
                    "form_1125e": {"officers": [{"name": "Carmen Sandiego", "ssn": "000-00-0033",
                                                 "percent_time": "100", "percent_common": "10",
                                                 "percent_preferred": "0", "compensation": "34973"}],
                                   "claimed_elsewhere": "0"}},
        # Scenario 5's Schedule B: hybrid method, construction / pyrotechnics, every question No.
        "schedule_b": schedule_b_no(**{"1": {"other": "Hybrid"}, "2a": "Construction", "2b": "Pyrotechnics"}),
        # Synthetic K-2/K-3 facts: no foreign activity, both shareholders notified, no requests.
        "k2k3": {"foreign_activity": {"none": True, "passive_category_only": None, "creditable_foreign_taxes": None,
                                      "on_payee_statement": None},
                 "notified": {"SH1": True, "SH5": True}, "filing_date": "2026-03-16", "k3_requests": []},
    }


def schedule_b_no(**changes):
    answers = {"1": "accrual", "2a": "Retail", "2b": "Goods", "4a": [], "4b": [], "5a": None, "5b": None,
               "6": False, "7": False, "8": None, "9": False, "10": {"a": False, "b": False, "c": False},
               "12": None, "13": False, "14a": False, "14b": None, "15": None, "16": False}
    answers.update(changes)
    return answers


def rebuild(q):
    w = q["allocation"]["workpaper"]
    q["allocation"]["digest"] = digest(w)
    return build(q)


class Form4562And4797WiringTests(unittest.TestCase):
    def test_section_c_reaches_return_text(self):
        q = ats5()
        q["form4562_amortization"] = {"section_c": {"answers": {"37": "No", "38": "Yes", "39": "No",
                                                                    "40": "No", "41": "No"},
                                                       "officer_or_owner_commuter": True}}
        out = build(q)
        self.assertEqual(out["form4562_amortization"]["section_c"]["exceptions"], ["38"])
        self.assertTrue(out["form4562_amortization"]["section_c"]["section_b_required_for_officer_commuter"])
        self.assertIn("Part V Section C exceptions: 38", out["text"])

    def test_part_vi_line44_must_be_in_line20(self):
        q = ats5()
        q["form4562_amortization"] = {"part_vi": {"current_year": [
            {"description": "Startup costs", "date_amortization_begins": "2025-07-01",
             "amortizable_amount": "18000.00", "code_section": "195", "period_months": 180,
             "percentage": None}]}}
        with self.assertRaisesRegex(WorkpaperError, "Form 1120-S page 1"):
            build(q)

    def _part3(self, flag=False):
        w = {"tax_year": 2025, "filer": "s_corporation", "source_id": "src-4797", "reviewed": True,
             "properties": [{"property_id": "BLDG", "description": "Synthetic BLDG",
                             "date_acquired": "2020-03-01", "date_sold": "2025-06-30", "section": "1250",
                             "casualty_or_theft": False, "line_20": "10000.00", "line_21": "8000.00",
                             "line_22": "3000.00",
                             "detail": {"straight_line": False, "residential_rental": False,
                                        "line_26a": "1000.00", "applicable_percentage": "100",
                                        "line_26d": "0"}}],
             "part_iv": []}
        if flag:
            w["s_corp_c_corp_3_years"] = True
        return {"workpaper": w, "digest": digest(w)}

    def test_section_291_workpaper_is_joined_to_form_4797(self):
        q = ats5()
        q["page1"]["form4797_inputs"] = {"part1": []}
        q["form4797_part3"] = self._part3(flag=True)
        # The Part III line 6/13 amounts replaced the old line 13 input; the return now
        # stops at the Form 4797 line 17 tie, proving the section 291 flag reached Form 4797.
        with self.assertRaisesRegex(WorkpaperError, "line 4 does not reconcile to Form 4797 line 17"):
            build(q)

    def test_section_291_refuses_non_s_corp_and_casualty(self):
        q = ats5()
        bad = self._part3(flag=True)
        bad["workpaper"]["filer"] = "partnership"
        bad["digest"] = digest(bad["workpaper"])
        q["form4797_part3"] = bad
        with self.assertRaisesRegex(WorkpaperError, "filer s_corporation"):
            build(q)


class AtsScenario5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = build(ats5())

    def test_page1(self):
        p = self.r["page1"]
        self.assertEqual((p["1c"], p["3"], p["6"], p["21"], p["22"]),
                         (D("1124560"), D("455195"), D("465234"), D("377314"), D("87920")))

    def test_schedule_k_and_line_18(self):
        k = self.r["schedule_k"]
        self.assertEqual((k["1"], k["2"], k["11"], k["16a"], k["16c"], k["16d"], k["18"]),
                         (D("87920"), D("3575"), D("11463"), D("486"), D("486"), D("35987"), D("80032")))

    def test_schedule_m1_ties(self):
        m1 = self.r["schedule_m1"]
        self.assertEqual((m1["4"], m1["7"], m1["result"]), (D("93368"), D("13336"), D("80032")))

    def test_schedule_l_and_item_f(self):
        self.assertEqual((self.r["schedule_l"]["beginning"]["15"], self.r["schedule_l"]["ending"]["27"]),
                         (D("163291"), D("498010")))
        self.assertEqual(self.r["header_f_total_assets"], D("498010"))   # item F as printed

    def test_k1s(self):
        a, b = self.r["k1s"]["SH1"], self.r["k1s"]["SH5"]
        self.assertEqual((a["1"], b["1"]), (D("43960"), D("43960")))
        self.assertEqual((a["2"], b["2"]), (D("1787.50"), D("1787.50")))   # printed 1,788 / 1,787
        self.assertEqual((a["11"], b["11"]), (D("5731.50"), D("5731.50")))
        self.assertEqual((a["16A"], a["16C"], b["16A"], b["16C"]), (D("243"),) * 4)
        self.assertEqual((a["16D"], b["16D"]), (D("17993"), D("17994")))   # as printed

    def test_m2(self):
        a = self.r["schedule_m2"]["lines"]["a"]
        self.assertEqual((a["2"], a["5"], a["7"]), (D("87920"), D("11949"), D("35987")))

    def test_text_and_no_open_items(self):
        self.assertEqual(self.r["open_items"], [])
        text = self.r["text"]
        for needle in ("DRAFT - NOT FOR FILING", "Schedule K (Form 1120-S)", "Schedule M-2 (Form 1120-S)",
                       "Issa Salesbury (000-00-0005)", "Gain on Sale Sec 179 Assets", "80032.00"):
            self.assertIn(needle, text)
        self.assertNotIn("MISSING", text)
        self.assertFalse(self.r["can_file"])


class OwnershipChange(unittest.TestCase):
    """Synthetic: A holds 60 and B 40 shares to June 30; then C buys A's 60 (181 and 184 days)."""

    def setUp(self):
        q = ats5()
        w = q["allocation"]["workpaper"]
        w["owner_ids"] = ["A", "B", "C"]
        w["ownership_periods"] = [period("2025-01-01", "2025-06-30", {"A": 60, "B": 40}, "r1"),
                                  period("2025-07-01", "2025-12-31", {"B": 40, "C": 60}, "r2")]
        w["actual_payments"] = [payment("1", "A", "10000", "2025-06-30"), payment("2", "B", "15987"),
                                payment("3", "C", "10000")]
        q["shareholders"] = {p: {"name": f"Shareholder {p}", "tin": f"000-00-000{i}"}
                             for i, p in enumerate("ABC", 1)}
        q["k2k3"]["notified"] = dict.fromkeys("ABC", True)
        w["schedule_k"]["15a"]["amount"] = "365"
        w["schedule_k"]["17a"]["amount"] = "730"
        self.q = q

    def test_daily_weights_for_spread_lines(self):
        r = rebuild(self.q)
        # A: 60/100 * 181/365; B: 40/100; C: 60/100 * 184/365.
        self.assertEqual([r["k1s"][p]["15A"] for p in "ABC"], [D("108.60"), D("146.00"), D("110.40")])
        self.assertEqual([r["k1s"][p]["17A"] for p in "ABC"], [D("217.20"), D("292.00"), D("220.80")])
        self.assertEqual(sum(r["k1s"][p]["1"] for p in "ABC"), D("87920"))

    def test_other_boxes_come_from_the_allocation_workpaper(self):
        w = self.q["allocation"]["workpaper"]
        w["schedule_k"]["8b"]["amount"] = "-365.00"
        w["schedule_k"]["8c"]["amount"] = "730.00"
        w["schedule_k"]["10"]["amount"] = "0.00"
        w["schedule_k"]["16f"]["amount"] = "182.50"
        self.q["schedule_m1"]["deductions_k_not_books"] = "13032.50"
        r = rebuild(self.q)
        self.assertEqual([r["k1s"][p]["8b"] for p in "ABC"], [D("-108.60"), D("-146.00"), D("-110.40")])
        self.assertEqual([r["k1s"][p]["8c"] for p in "ABC"], [D("217.20"), D("292.00"), D("220.80")])
        self.assertEqual([r["k1s"][p]["16F"] for p in "ABC"], [D("54.30"), D("73.00"), D("55.20")])
        self.assertEqual(sum(r["k1s"][p]["16F"] for p in "ABC"), D("182.50"))

    def test_coded_lines_are_open_items(self):
        self.q["allocation"]["workpaper"]["schedule_k"]["12a"]["amount"] = "1000"
        self.q["schedule_m1"]["deductions_k_not_books"] = "13850"
        r = rebuild(self.q)
        self.assertTrue(any("line 12a" in item for item in r["open_items"]))
        self.assertEqual(r["schedule_k"]["18"], D("79032"))


class Gates(unittest.TestCase):
    def check(self, change, text):
        q = ats5()
        change(q)
        with self.assertRaisesRegex(WorkpaperError, text):
            rebuild(q)

    def test_m1_must_tie(self):
        self.check(lambda q: q["schedule_m1"].update(net_income_per_books="90000"), "M-1 line 8")

    def test_schedule_l_must_balance(self):
        self.check(lambda q: q["schedule_l"]["ending"].update({"1": "9215"}), "line 15 does not equal line 27")

    def test_line_1_must_be_page1_line22(self):
        def change(q):
            w = q["allocation"]["workpaper"]
            w["schedule_k"]["1"]["amount"] = "87921"
            w["page1_line22"]["amount"] = "87921"
        self.check(change, "page 1 line 22")

    def test_3c_must_be_3a_less_3b(self):
        self.check(lambda q: q["schedule_k_other_lines"].update({"3a": "100"}), "3c")

    def test_aep_dividends_refused(self):
        self.check(lambda q: q["schedule_k_other_lines"].update({"17c": "5"}), "17c")

    def test_shareholders_must_match(self):
        self.check(lambda q: q["shareholders"].pop("SH5"), "shareholders")

    def test_other_lines_only_manual_ones(self):
        self.check(lambda q: q["schedule_k_other_lines"].update({"15a": "1"}), "schedule_k_other_lines")

    def test_line9_must_equal_form4797_line7(self):
        def change(q):
            w = q["allocation"]["workpaper"]
            w["schedule_k"]["9"]["amount"] = "100"
            q["schedule_m1"]["income_k_not_books"] = "2985"
        self.check(change, "Form 4797 line 7")


if __name__ == "__main__":
    unittest.main()


class WholeDollars(unittest.TestCase):
    def test_scenario5_k1s_as_printed(self):
        q = ats5()
        q["whole_dollars"] = True
        r = build(q)
        a, b = r["k1s"]["SH1"], r["k1s"]["SH5"]
        self.assertEqual((a["2"], b["2"]), (D("1788"), D("1787")))
        self.assertEqual((a["11"], b["11"]), (D("5732"), D("5731")))
        self.assertEqual((a["16D"], b["16D"]), (D("17993"), D("17994")))
        self.assertNotIn("1787.50", r["text"])
        self.assertIn("1788.00", r["text"])

    def test_cents_on_schedule_k_refused(self):
        q = ats5()
        q["whole_dollars"] = True
        q["allocation"]["workpaper"]["schedule_k"]["17a"]["amount"] = "10.25"
        q["allocation"]["digest"] = digest(q["allocation"]["workpaper"])
        with self.assertRaisesRegex(WorkpaperError, "whole dollars"):
            build(q)

    def test_flag_must_be_bool(self):
        q = ats5()
        q["whole_dollars"] = "yes"
        with self.assertRaisesRegex(WorkpaperError, "true or false"):
            build(q)


class CodedBoxes(unittest.TestCase):
    """K-1 boxes 12 and 13 by code (i1120s 2025 lines 12a and 13g; codes from i1120ssk 2025 List of Codes).

    Hand check with the OwnershipChange daily weights (A 0.6 x 181/365, B 0.4, C 0.6 x 184/365):
    12A 700 -> 208.27 / 280.00 / 211.73; 12B 300 -> 89.26 / 120.00 / 90.74; 13ZZ 365 -> 108.60 /
    146.00 / 110.40.
    """

    def setUp(self):
        oc = OwnershipChange()
        oc.setUp()
        self.q = oc.q
        self.q["allocation"]["workpaper"]["schedule_k"]["12a"]["amount"] = "1000"
        self.q["allocation"]["workpaper"]["schedule_k"]["13g"]["amount"] = "365"
        self.q["schedule_m1"]["deductions_k_not_books"] = "13850"
        self.q["coded_items"] = {"12a": {"A": "700", "B": "300"},
                                 "13g": {"ZZ": [{"type": "Retained section 48 credit", "amount": "365"}]}}

    def test_codes_spread_by_daily_weights(self):
        r = rebuild(self.q)
        self.assertEqual([r["k1s"][p]["12A"] for p in "ABC"], [D("208.27"), D("280.00"), D("211.73")])
        self.assertEqual([r["k1s"][p]["12B"] for p in "ABC"], [D("89.26"), D("120.00"), D("90.74")])
        self.assertEqual([r["k1s"][p]["13ZZ"] for p in "ABC"], [D("108.60"), D("146.00"), D("110.40")])
        self.assertFalse(any("12a" in item or "13g" in item for item in r["open_items"]))
        self.assertIn("Other deductions: Cash contributions (60%)", r["text"])
        self.assertIn("Credits: Other credits", r["text"])
        # One code ZZ type: ZZ* with the amount and a statement naming the type (2025 i1120s line 13g).
        self.assertEqual(r["zz_statements"]["A"], [{"box": "13", "code": "ZZ*", "entry": "108.60",
                                                    "types": [{"type": "Retained section 48 credit",
                                                               "amount": "108.60"}]}])

    def test_code_zz_with_several_types(self):
        self.q["coded_items"]["13g"] = {"ZZ": [{"type": "Credit one", "amount": "65"},
                                               {"type": "Credit two", "amount": "300"}]}
        r = rebuild(self.q)
        a = r["zz_statements"]["A"][0]
        self.assertEqual(a["entry"], "STMT")
        # A's 108.60 split 65/365 and 300/365: 19.34 and 89.26 (adds back to 108.60).
        self.assertEqual([t["amount"] for t in a["types"]], ["19.34", "89.26"])
        self.q["coded_items"]["13g"] = {"ZZ": "365"}
        self.assertTrue(any("code ZZ needs a statement" in i for i in rebuild(self.q)["open_items"]))
        for bad in ([{"type": " ", "amount": "365"}], [{"type": "x"}], []):
            self.q["coded_items"]["13g"] = {"ZZ": bad}
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                rebuild(self.q)

    def test_whole_dollars(self):
        self.q["whole_dollars"] = True
        r = rebuild(self.q)
        self.assertEqual([r["k1s"][p]["12A"] for p in "ABC"], [D("208"), D("280"), D("212")])
        self.assertEqual(sum(r["k1s"][p]["12B"] for p in "ABC"), D("300"))

    def test_codes_must_add_up_to_line(self):
        self.q["coded_items"]["12a"]["B"] = "200"
        with self.assertRaisesRegex(WorkpaperError, "add up to"):
            rebuild(self.q)

    def test_code_must_belong_to_line(self):
        self.q["coded_items"]["12a"] = {"C": "1000"}
        with self.assertRaisesRegex(WorkpaperError, "doesn't belong"):
            rebuild(self.q)

    def test_code_g_conservation_refused(self):
        self.q["coded_items"]["12b"] = {"G": "0"}
        with self.assertRaisesRegex(WorkpaperError, "code G"):
            rebuild(self.q)

    def test_uncoded_line_stays_open(self):
        del self.q["coded_items"]["13g"]
        r = rebuild(self.q)
        self.assertTrue(any("line 13g" in item for item in r["open_items"]))


class AccumulatedEarningsInTheReturn(unittest.TestCase):
    def q(self, line17c):
        q = ats5()
        q["schedule_m2"]["scope"] = dict(q["schedule_m2"]["scope"], **{M2_SCOPE[0]: False})
        q["schedule_m2"]["beginning"] = dict(q["schedule_m2"]["beginning"], c="10000")
        q["schedule_m2"]["accumulated_earnings"] = {"aep_first": True, "forego_ptep": False,
                                                    "deemed_dividend": False}
        q["schedule_k_other_lines"]["17c"] = line17c
        return q

    def test_aep_first_dividend_on_line_17c(self):
        # Election to distribute AE&P first: 10,000 of the 35,987 distributions are AE&P dividends.
        r = build(self.q("10000"))
        self.assertEqual(r["schedule_m2"]["lines"]["c"]["7"], Decimal("10000"))
        self.assertEqual(r["schedule_m2"]["lines"]["a"]["7"], Decimal("25987"))
        self.assertEqual(r["form_1099_div_aep_dividends"], Decimal("10000"))

    def test_line_17c_must_match(self):
        with self.assertRaisesRegex(WorkpaperError, "17c"):
            build(self.q("0"))


class K2InTheReturn(unittest.TestCase):
    def test_parts_ii_and_iii_by_daily_weights(self):
        q = ats5()
        q["k2"] = {"part2": {"items": [{"line": "1", "column": "d", "amount": "1001.00", "country": "CA"}]},
                   "part3_section3": {"taxes": {"method": "accrued", "line1": [
                       {"country": "CA", "type": "OTHS", "amounts": {"d_foreign": "150.01"}}]}}}
        r = build(q)
        parts = r["k2_k3"]
        self.assertEqual([parts["part2"]["k3"][p]["lines"]["1"]["total"]["d"] for p in ("SH1", "SH5")],
                         [Decimal("500.50"), Decimal("500.50")])
        self.assertEqual([parts["part3_section3"]["k3"][p]["line1"]["total"]["g"] for p in ("SH1", "SH5")],
                         [Decimal("75.01"), Decimal("75.00")])


class Form8825InTheReturn(unittest.TestCase):
    def form8825(self, rent):
        amounts = {"2a": rent, "2b": "0", **{k: "0" for k in ("3", "4", "5", "6", "7", "8", "9", "10", "11",
                                                              "12", "13", "14", "15", "16", "17")}}
        w = {"tax_year": 2025, "filer": "s_corporation", "schedule_m3_required": False,
             "properties": [{"property_id": "P1", "activity_id": "ACT1", "address": "1 Example St, Anytown 00000",
                             "type_code": 2, "type_description": None, "other_information_code": None,
                             "fair_rental_days": 365, "personal_use_days": 0, "amounts": amounts,
                             "schedule_a": None}],
             "form_4797_gains": [], "pass_through_items": [], "source_id": "src-8825", "reviewed": True}
        return {"workpaper": w, "digest": digest(w)}

    def test_line_23_ties_and_counts_in_receipts(self):
        base = build(ats5())["total_receipts"]
        q = ats5()
        q["form8825"] = self.form8825("3575.00")      # Schedule K line 2 of scenario 5
        r = build(q)
        self.assertEqual(r["form8825"]["receipts"], Decimal("3575.00"))
        self.assertEqual(r["total_receipts"], base + Decimal("3575.00"))

    def test_line_23_must_equal_schedule_k_line_2(self):
        q = ats5()
        q["form8825"] = self.form8825("3000.00")
        with self.assertRaisesRegex(WorkpaperError, "Form 8825 line 23"):
            build(q)


class SmallCorporationQuestion11(unittest.TestCase):
    """2025 i1120s Schedule B question 11: receipts and total assets under $250,000 means Schedules
    L and M-1 aren't required; item F still takes total assets."""

    def q(self):
        q = ats5()
        zero = dict.fromkeys(q["page1"], "0")
        page1 = dict(zero, gross_receipts="100000", salaries="40000", rents="20000", cost_of_goods_sold="0",
                     compensation_officers="0",
                     excess_net_passive_inputs=q["page1"]["excess_net_passive_inputs"])
        page1["excess_net_passive_inputs"] = dict(page1["excess_net_passive_inputs"], gross_receipts="100000")
        for key in ("form4797_inputs", "other_income_inputs", "other_deductions_inputs"):
            page1.pop(key)
        q["page1"] = page1
        del q["sources"]
        w = workpaper({"1": "40000", "16d": "10000"},
                      [period("2025-01-01", "2025-12-31", {"SH1": 50, "SH5": 50}, "stock-ledger")],
                      ["SH1", "SH5"], [payment("1", "SH1", "5000"), payment("2", "SH5", "5000")], "40000")
        q["allocation"] = {"workpaper": w, "digest": digest(w)}
        q["schedule_m2"] = dict(q["schedule_m2"], beginning={"a": "0", "b": "0", "c": "0", "d": "0"},
                                other_adjustments=[])
        del q["schedule_l"], q["schedule_m1"]
        q["total_assets_end"] = "60000"
        q["schedule_b"] = schedule_b_no()
        return q

    def test_schedules_l_and_m1_left_out(self):
        r = build(self.q())
        self.assertTrue(r["schedule_b"]["11"])
        self.assertIsNone(r["schedule_l"])
        self.assertIsNone(r["schedule_m1"])
        self.assertEqual(r["header_f_total_assets"], D("60000"))
        self.assertEqual(r["schedule_m2"]["lines"]["a"]["8"], D("30000"))
        self.assertIn("Schedules L and M-1 aren't required", r["text"])

    def test_not_allowed_when_question_11_is_no(self):
        q = self.q()
        q["total_assets_end"] = "300000"
        with self.assertRaisesRegex(WorkpaperError, "question 11"):
            build(q)
        q = self.q()
        del q["total_assets_end"]
        with self.assertRaisesRegex(WorkpaperError, "total_assets_end"):
            build(q)


class K2LaterParts(unittest.TestCase):
    """Schedule K-2 (Form 1120-S) Parts III Sections 1-2, IV, V, VI and VII through the Form 1065 modules."""

    def test_parts_by_daily_weights(self):
        from test_k2_part3_factors import s2
        from test_k2_part5 import row as dist_row
        from test_k2_part6 import cfc
        from test_k2_part7 import row as pfic_row
        from test_k2_part8 import sheet
        q = ats5()
        q["k2"] = {"part3_factors": {"reviewed": True, "section2": s2(d={"1": "1000.00"})},
                   "part4": {"rows": [dist_row()], "reviewed": True, "pfic_as_to_shareholder": {"SH1": False, "SH5": False}},
                   "part5": {"separate_category": "GENERAL", "us_source": False,
                             "cfcs": [cfc(e="1000.00", g="4000.00")], "reviewed": True},
                   "part6": {"rows": [pfic_row()]},
                   "part7": [sheet()]}
        k = build(q)["k2_k3"]
        self.assertEqual([k["part3_factors"]["k3"][p]["section2"]["total"]["1"] for p in ("SH1", "SH5")],
                         [Decimal("500.00"), Decimal("500.00")])
        self.assertEqual(set(k), {"part3_factors", "part4", "part5", "part6", "part7"})

    def test_reserved_line_and_missing_sections(self):
        from test_k2_part3_factors import s2
        q = ats5()
        q["k2"] = {"part3_factors": {"reviewed": True, "section2": s2(a={"2": "5.00", "1": "10.00"})}}
        with self.assertRaisesRegex(WorkpaperError, "reserved"):
            build(q)
        q["k2"] = {"part3_factors": {"reviewed": True, "section5": {}}}
        with self.assertRaisesRegex(WorkpaperError, "Sections 1 and 2"):
            build(q)


class K2PartI(unittest.TestCase):
    def test_boxes(self):
        ok = {"attached": True, "reviewed": True}
        q = ats5()
        q["k2"] = {"part1": {"k2": {"7": ok, "10": ok}, "k3": {"7": ok, "10": ok, "12": ok}}}
        p = build(q)["k2_k3"]["part1"]
        self.assertEqual([b["caption"] for b in p["k2"]], ["Form 8858 information", "Shareholder loan transactions"])
        self.assertEqual([b["shareholder_share"] for b in p["k3"]], [False, True, False])
        for bad in ({"k2": {"12": ok}}, {"k2": {"7": ok}}, {"k3": {"14": ok}}, {"k2": {"1": {"attached": True}}}):
            q["k2"] = {"part1": bad}
            with self.assertRaises(WorkpaperError):
                build(q)


class AmtDepreciationAssets(unittest.TestCase):
    # 2025 i1120s line 15a: 200% DB property refigured with 150% DB (Pub. 946 Tables A-1 and A-14).
    def test_line_15a_matches_the_asset_list(self):
        q = ats5()
        # 7-year half-year property placed in service in 2024, basis 7,000: regular 24.49% = 1,714.30,
        # AMT 19.13% = 1,339.10, line 15a 375.20.
        q["amt_depreciation_assets"] = {"short_year": False, "disposals": False, "reviewed": True, "assets": [
            {"asset_id": "Truck", "placed_in_service_year": 2024, "basis": "7000.00", "regular_method": "200DB",
             "recovery_years": 7, "convention": "half_year", "section_1250": False,
             "special_allowance": "not_eligible"}]}
        with self.assertRaisesRegex(WorkpaperError, "375.20"):
            build(q)
        q["allocation"]["workpaper"]["schedule_k"]["15a"]["amount"] = "375.20"
        r = rebuild(q)
        self.assertEqual(r["schedule_k"]["15a"], Decimal("375.20"))
        self.assertEqual(r["amt_depreciation"]["assets"][0]["amt"], Decimal("1339.10"))


class Form4255OnLine23c(unittest.TestCase):
    """i1120s (2025) line 23c: investment credit recapture of credits from years before the S election, from
    Form 4255 (i4255 Example 1 figures: 36,000 used, 60% recapture, 21,600)."""
    def test_recapture_joins_line_23c(self):
        prop = {"property_id": "A", "description": "Energy property (section 48)", "original_rate": "0.10",
                "credit_base": "1000000", "financing_change": "0", "credit_limit": None, "credit_taken": "36000",
                "worksheet1_unused_credits": "0", "carryforward": None,
                "disposition": {"placed_in_service": "2023-01-15", "ceased": "2025-06-15",
                                "worksheet2_unused_credits": "0", "zero_years_rule": False,
                                "section_50a3a_expansion": False}}
        q = ats5()
        q["form_4255"] = {"properties": [prop], "credits_from_years_before_s_corporation": True}
        q["page1"]["other_line23c_taxes"] = "21600"
        r = build(q)
        self.assertEqual(r["form_4255"]["20"], D("21600.00"))
        self.assertEqual(r["page1"]["23c"], D("21600"))
        self.assertTrue(any("From Form 4255" in i for i in r["open_items"]))
        self.assertFalse(any("Look-back interest" in i for i in r["open_items"]))
        q["page1"]["other_line23c_taxes"] = "0"
        with self.assertRaisesRegex(Exception, "21600.00"):
            build(q)
        q["form_4255"]["credits_from_years_before_s_corporation"] = False
        with self.assertRaisesRegex(Exception, "before the S"):
            build(q)


def ats5_2024():
    """ATS scenario 5 moved to a synthetic 2024 year: the allocation dates and the K-2/K-3 filing date move a
    year back, and the Form 4797 amount (2025-only inputs) becomes other income, so line 21 stays the same."""
    q = ats5()
    q["k2k3"]["filing_date"] = "2025-08-31"
    q["page1"].pop("form4797_inputs")
    q["page1"].update(gain_form_4797="0", other_income="10039")
    q["page1"]["other_income_inputs"]["items"].append(
        {"description": "Synthetic 2024 other income", "income_type": "other", "source_reference": "test-2024",
         "amount": "5179", "trade_or_business": True, "included_lines_1_to_4": False})
    w = q["allocation"]["workpaper"]
    w.update(tax_year=2024, return_id="1120s-2024")
    w["ownership_periods"][0].update(start="2024-01-01", end="2024-12-31")
    for pay in w["actual_payments"]:
        pay["date"] = "2024-12-31"
    q["allocation"]["digest"] = digest(w)
    return q


class Year2024Refuses2025Inputs(unittest.TestCase):
    def test_2024_schedules_k2_k3(self):
        # f1120sk2--2024 has the 2025 lines (no Amended box); i1120s23--2024 has no small S corporation exception.
        q = ats5_2024()
        q["k2"] = {"part2": {"items": [{"line": "1", "column": "d", "amount": "1001.00", "country": "CA"}]}}
        r = build(q, tax_year=2024)
        self.assertEqual(r["k2_k3"]["part2"]["k3"]["SH1"]["lines"]["1"]["total"]["d"], Decimal("500.50"))
        self.assertTrue(any("2024 Schedules K-2 and K-3 (Form 1120-S)" in i for i in r["open_items"]))
        self.assertFalse(r["k2k3"]["small_corporation_exception"])

    def test_2024_form_4136_line_24c(self):
        # Form 4136 (2024) line 3a: 1,000 gallons of undyed diesel, off-highway business use (type 2),
        # x $.243 = 243.00, which goes on 2024 Form 1120-S line 24c.
        q = ats5_2024()
        q["form_4136"] = {"reviewed": True, "rows": [{"row": "3a", "gallons": "1000", "use_type": "2"}]}
        q["page1"]["fuel_credit"] = "243.00"
        r = build(q, tax_year=2024)
        self.assertEqual(r["form_4136"]["17"], Decimal("243.00"))
        q["page1"]["fuel_credit"] = "0"
        with self.assertRaisesRegex(Exception, "24c"):
            build(q, tax_year=2024)
