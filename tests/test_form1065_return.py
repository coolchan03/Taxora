"""End to end: a simple synthetic two-partner partnership from entered data to the return set."""
import copy
import re
import unittest
from decimal import Decimal

from taxora.form1065_return import OTHER_LINES, build
from taxora.form1065_schedules import SCHEDULE_L_ASSET_LINES, SCHEDULE_L_LIABILITY_LINES
from taxora.individual_payroll import WorkpaperError, digest
from taxora.partnership_workpapers import ALLOCATION_SCHEMA, DEBT, K_LINES, ORDINARY_FIELDS, PERIODS, SCOPE
from tests.test_form1065_schedule_b import base
from tests.test_k2_part4 import inputs as part4_inputs

ZERO_PAGE1 = ("returns_allowances", "cost_of_goods_sold", "ordinary_income_other_partnerships",
              "net_farm_profit", "net_gain_4797", "other_income", "guaranteed_payments", "repairs",
              "bad_debts", "rent", "taxes_licenses", "interest", "depreciation_16a",
              "depreciation_1125a_16b", "depletion", "retirement", "employee_benefits",
              "energy_efficient_20")


PR = {"entity": False, "designated_individual": None,
      "representative": {"first_name": "Pat", "last_name": "Example", "street": "100 Sample Road",
                         "city": "Springfield", "state": "IL", "zip": "62701", "phone": "555-555-0100"}}


PREPARER = {"irs_may_discuss": True, "paid_preparer": {
    "name": "Sam Preparer", "ptin": "P00000001", "self_employed": False, "firm_name": "Example Tax Firm",
    "firm_ein": "00-0000003", "firm_address": "5 Ledger Lane, Springfield, IL 62701", "phone": "555-555-0101"}}


def m(n, source):
    return {"amount": str(n), "source_id": source, "reviewed": True}


def workpaper():
    ordinary = dict.fromkeys(ORDINARY_FIELDS, 0)
    ordinary.update(gross_receipts=150000, wages=40000, other_deductible_expenses=30000)
    k = dict.fromkeys(K_LINES, 0)
    k.update({"1": 80000, "5": 1000, "19A": 50000})
    zero_debt = {p: {d: m(0, f"debt-{p}-{d}") for d in DEBT} for p in PERIODS}
    return {"schema": ALLOCATION_SCHEMA, "tax_year": 2025, "client_id": "simple-partnership",
            "return_id": "1065-2025", "revision_id": "rev1", "scope": dict.fromkeys(SCOPE, True),
            "ordinary": {n: m(v, "ledger-" + n) for n, v in ordinary.items()},
            "page1_line23": m(80000, "page1"),
            "schedule_k": {n: m(v, "k-" + n) for n, v in k.items()},
            "owners": [{"owner_id": o, "allocation_units": 50, "agreement_source_id": "agreement-" + o,
                        "reviewed": True, "liabilities": copy.deepcopy(zero_debt)} for o in ("A", "B")],
            "payments": [{"allocation_id": f"txn-{o}", "source_id": f"bank-{o}", "date": "2025-12-31",
                          "owner_id": o, "line": "19A", "amount": "25000", "reviewed": True} for o in ("A", "B")],
            "liability_controls": copy.deepcopy(zero_debt),
            "contribution_control": m(0, "contributions"), "unhandled_items": []}


def period(cash, capital):
    assets = dict.fromkeys(SCHEDULE_L_ASSET_LINES, "0")
    assets["1"] = cash
    lc = dict.fromkeys(SCHEDULE_L_LIABILITY_LINES, "0")
    lc["21"] = capital
    return {"assets": assets, "liabilities_capital": lc}


def item_l(o):
    return {"beginning": "10000", "contributions": "0", "current_year_income_loss": "40500",
            "other_increase_decrease": "0", "withdrawals_distributions": "25000", "ending": "25500"}


def return_input(general=False):
    w = workpaper()
    cols = dict.fromkeys(("corporate", "individual_active", "individual_passive", "partnership",
                          "exempt_organization", "nominee_other"), "0")
    analysis = {"general": dict(cols), "limited": dict(cols)}
    analysis["general" if general else "limited"]["individual_passive"] = "81000"
    answers = base()
    return {
        "header": {"A": "Consulting", "B": "Services", "C": "541600", "D": "00-0000001", "E": "2020-01-15",
                   "F": "51000.00", "G": [], "H": "1", "H_other": None, "partners_during_year": ["A", "B"],
                   "J": False},
        "page1": dict(dict.fromkeys(ZERO_PAGE1, "0.00"), gross_receipts="150000.00", salaries="40000.00",
                      other_deductions="30000.00"),
        "tax_payment": dict.fromkeys(("24", "25", "26", "27", "29", "30"), "0"),
        "schedule_b": {"answers": answers, "question_10": {"section_754_election": False, "effective_date": None},
                       "partnership_representative": copy.deepcopy(PR)},
        "allocation": {"workpaper": w, "digest": digest(w)},
        "schedule_k_other_lines": dict.fromkeys(OTHER_LINES, "0"),
        "net_income_analysis": analysis,
        "schedule_l": {"beginning": period("20000", "20000"), "end": period("51000", "51000")},
        "schedule_m1": {"net_income_per_books": "81000", "income_on_k_not_books": "0", "guaranteed_payments": "0",
                        "expenses_on_books_not_on_k": "0", "tax_exempt_interest": "0",
                        "deductions_on_k_not_books": "0"},
        "schedule_m2": {"beginning": "20000", "contrib_cash": "0", "contrib_property": "0", "net_income": "81000",
                        "other_increases": "0", "distributions_cash": "50000", "distributions_property": "0",
                        "other_decreases": "0"},
        "item_l": {o: item_l(o) for o in ("A", "B")},
        "preparer": copy.deepcopy(PREPARER),
        "investment_income": {"entered_by": "preparer",
                              "partners": {o: {"20A": "500", "20B": "0"} for o in ("A", "B")}},
        "other_deductions": [
            {"description": "Office supplies", "source_reference": "ledger-6100", "amount": "12000.00",
             "allowable_trade_or_business": True, "reported_elsewhere": False},
            {"description": "Professional fees", "source_reference": "ledger-6200", "amount": "18000.00",
             "allowable_trade_or_business": True, "reported_elsewhere": False}],
    }


class Form4562WiringTests(unittest.TestCase):
    @staticmethod
    def amortization_row():
        return {"description": "Startup costs", "date_amortization_begins": "2025-07-01",
                "amortizable_amount": "18000.00", "code_section": "195", "period_months": 180,
                "percentage": None}

    def test_section_c_reaches_return_and_review_text(self):
        q = return_input()
        q["form4562_amortization"] = {"section_c": {"answers": {"37": "No", "38": "No", "39": "No",
                                                                    "40": "Yes", "41": "No"}}}
        out = build(q)
        self.assertEqual(out["page1_line23"], "80000.00")
        self.assertEqual(out["form4562_amortization"]["section_c"]["exceptions"], ["40"])
        self.assertIn("Part V Section C exceptions: 40", out["text"])

    def test_part_vi_line44_must_be_in_line21(self):
        q = return_input()
        q["form4562_amortization"] = {"part_vi": {"current_year": [self.amortization_row()]}}
        with self.assertRaisesRegex(WorkpaperError, "line 21"):
            build(q)
        q["page1"]["other_deductions"] = "30600.00"
        with self.assertRaisesRegex(WorkpaperError, "allocation's page 1 line 23"):
            build(q)   # line 21 tie to the synthesized statement passed

    def test_part_vi_duplicate_source_refused(self):
        q = return_input()
        q["form4562_amortization"] = {"part_vi": {"current_year": [self.amortization_row()]}}
        q["page1"]["other_deductions"] = "30600.00"
        q["other_deductions"].append({"description": "Amortization", "source_reference": "Form 4562 (2025) Part VI line 44",
                                       "amount": "600.00", "allowable_trade_or_business": True,
                                       "reported_elsewhere": False})
        with self.assertRaisesRegex(WorkpaperError, "already lists"):
            build(q)


class SimplePartnershipReturn(unittest.TestCase):
    def test_limited_partners_leave_only_qbi_open(self):
        out = build(return_input())
        self.assertEqual(out["open_parts"], [])
        self.assertEqual(out["page1_line23"], "80000.00")
        missing = [l for l in out["text"].splitlines() if l.rstrip().endswith("MISSING")]
        # Box 16 waits on the K-2/K-3 decision. Box 20 prints its code A rows, and the 199A
        # statement is still an open item below.
        self.assertEqual(len(missing), 2)
        self.assertEqual(sum("Schedule K-3" in l for l in missing), 2)
        self.assertFalse(out["complete"])
        self.assertIn("Schedule K-1 for partner B", out["text"])
        self.assertTrue(any("199A" in i for i in out["open_items"]))
        self.assertFalse(any("Self-employment" in i for i in out["open_items"]))
        self.assertFalse(out["ready_for_review"])
        self.assertFalse(out["can_file"])

    def test_page1_tax_and_payment(self):
        q = return_input()
        q["tax_payment"]["30"] = "100"
        out = build(q)
        self.assertIn("32a  Overpayment", out["text"])
        self.assertRegex(out["text"], r"32a  Overpayment\s+100.00")
        q["tax_payment"]["27"] = "5"
        with self.assertRaises(ValueError):
            build(q)

    def test_k1s_tie_to_schedule_k(self):
        out = build(return_input())
        text = out["text"]
        self.assertIn("40000.00", text)   # each partner's box 1
        self.assertIn("80000.00", text)   # Schedule K line 1
        self.assertEqual(text.count("Box 19, code A"), 2)

    def test_general_individual_partners_leave_self_employment_open(self):
        out = build(return_input(general=True))
        self.assertTrue(any("Self-employment" in i for i in out["open_items"]))
        self.assertFalse(out["complete"])  # K-1 box 14 stays MISSING

    def test_entered_self_employment_closes_box_14(self):
        q = return_input(general=True)
        q["self_employment"] = {"entered_by": "preparer", "partners": {
            "A": {"A": "40000", "B": "0", "C": "75000"}, "B": {"A": "40000", "B": "0", "C": "75000"}}}
        out = build(q)
        self.assertFalse(any("Self-employment" in i for i in out["open_items"]))
        self.assertTrue(any("entered by the preparer" in n for n in out["review_notes"]))
        text = out["text"]
        self.assertRegex(text, r"14a .*80000\.00")
        self.assertRegex(text, r"14c .*150000\.00")
        self.assertIn("40000.00", text)
        q["schedule_k_other_lines"]["14a"] = "1"
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_rental_partnership_needs_form_8825(self):
        from tests.test_form8825 import prop, q as q8825
        q = return_input()
        w = q["allocation"]["workpaper"]
        w["schedule_k"]["2"] = m(12000, "k-2")
        q["allocation"]["digest"] = digest(w)
        q["net_income_analysis"]["limited"]["individual_passive"] = "93000"
        q["schedule_m1"]["net_income_per_books"] = "93000"
        out = build(q)
        self.assertIn("Form 8825 (Rental Real Estate Income and Expenses)", out["open_parts"])
        x = q8825([prop("P1")])
        q["form8825"] = {"workpaper": x, "digest": digest(x)}
        out = build(q)
        self.assertNotIn("Form 8825 (Rental Real Estate Income and Expenses)", out["open_parts"])
        q["form8825"]["digest"] = "0" * 64
        with self.assertRaises(Exception):
            build(q)
        # 2024: Form 8825 (Rev. November 2018), line 21 to Schedule K line 2.
        from tests.test_form8825_2018 import prop as prop18, q as q18
        x = q18([prop18("P1")])
        q["form8825"] = {"workpaper": x, "digest": digest(x)}
        out = build(q, tax_year=2024)
        self.assertIn("Form 8825 (Rev. November 2018)", out["text"])
        self.assertIn("Combine lines 18a through 20a  12000.00", out["text"])
        with self.assertRaisesRegex(WorkpaperError, "tax year must be the return's"):
            build(q)

    def test_depreciation_and_form_4562(self):
        from tests.test_hoa_4562 import inventory
        q = return_input()
        q["page1"].update(depreciation_16a="552.00", other_deductions="29448.00")
        q["other_deductions"][1]["amount"] = "17448.00"
        out = build(q)
        self.assertTrue(any(i.startswith("Page 1 line 16a") for i in out["open_items"]))
        q["depreciation"] = {"form4562_required": True, "form4562": inventory()}
        out = build(q)
        self.assertFalse(any(i.startswith("Page 1 line 16a") for i in out["open_items"]))
        self.assertIn("Form 4562 (2025) line 22, total depreciation: 552.00", out["text"])
        q["depreciation"] = {"form4562_required": False}
        self.assertFalse(any(i.startswith("Page 1 line 16a") for i in build(q)["open_items"]))
        # i4562 (2025) Who Must File: with every item answered no, the form isn't required; any yes refuses.
        who = {k: False for k in ("placed_in_service_2025", "section179", "listed_property",
                                  "vehicle_other_than_schedule_c", "amortization_begins_2025")}
        q["depreciation"] = {"form4562_required": False, "who_must_file": who}
        self.assertIn("Form 4562 (2025) not required", build(q)["text"])
        q["depreciation"] = {"form4562_required": False, "who_must_file": dict(who, listed_property=True)}
        with self.assertRaisesRegex(WorkpaperError, "listed property"):
            build(q)
        q["depreciation"] = {"form4562_required": False, "who_must_file": {"section179": False}}
        with self.assertRaisesRegex(WorkpaperError, "who_must_file needs"):
            build(q)
        # 2024: the i4562 (2024) Who Must File items with 2024 in place of 2025; the Form 4562 workpaper is 2025-only.
        who24 = {k.replace("2025", "2024"): v for k, v in who.items()}
        q["depreciation"] = {"form4562_required": False, "who_must_file": who24}
        self.assertIn("Form 4562 (2024) not required", build(q, tax_year=2024)["text"])
        q["depreciation"] = {"form4562_required": False, "who_must_file": who}
        with self.assertRaisesRegex(WorkpaperError, "who_must_file needs"):
            build(q, tax_year=2024)
        # 2024 Form 4562 workpaper: a 5-year pump placed 2024-03-01 (acquired 2024-01-10), basis 1,000: 60% special
        # allowance 600.00 (i4562 2024), then 20.00% of 400 = 80.00; a 2023 desk, basis 100, year 2: 32.00% = 32.00.
        # Line 22 = 712.00.
        inv24 = dict(reviewed=True, assets=[
            dict(id="Pump", placed="2024-03-01", years=5, basis="1000", treatment="2024-01-10"),
            dict(id="Desk", placed="2023-01-01", years=5, basis="100", treatment="HY")])
        q["depreciation"] = {"form4562_required": True, "form4562": inv24}
        q["page1"].update(depreciation_16a="712.00", other_deductions="29288.00")
        q["other_deductions"][1]["amount"] = "17288.00"
        self.assertIn("Form 4562 (2024) line 22, total depreciation: 712.00", build(q, tax_year=2024)["text"])
        q["depreciation"]["form4562"] = dict(inv24, listed_property={})
        with self.assertRaisesRegex(Exception, "placed_2024"):
            build(q, tax_year=2024)
        # 2024 Part V: a 2023 sedan in its second year, 32% x 30,000 = 9,600 (under the 2024 $19,500 limit),
        # goes to line 21, so line 22 = 712 + 9,600 = 10,312.
        from tests.test_year_2024_depreciation import later
        q["depreciation"]["form4562"] = dict(inv24, listed_property={"placed_earlier": [later()]})
        q["page1"].update(depreciation_16a="10312.00", other_deductions="19688.00")
        q["other_deductions"][1]["amount"] = "7688.00"
        text = build(q, tax_year=2024)["text"]
        self.assertIn("Form 4562 (2024) line 21, listed property from Part V line 28: 9600.00", text)
        self.assertIn("Form 4562 (2024) line 22, total depreciation: 10312.00", text)
        q["page1"].update(depreciation_16a="552.00", other_deductions="29448.00")
        q["other_deductions"][1]["amount"] = "17448.00"
        q["depreciation"] = {"form4562_required": True, "form4562": dict(inventory(), assets=inventory()["assets"][:1])}
        with self.assertRaisesRegex(WorkpaperError, "16a"):
            build(q)

    def test_section_179_goes_to_schedule_k_line_12(self):
        # i4562 (2025) line 22: a partnership leaves the line 12 section 179 deduction off line 22.
        from tests.test_hoa_4562 import inventory
        form = dict(inventory(), section179={"eligible": {"Pump": "400"}, "active_income": "100000",
                                             "carryover": "0", "confirmed": True})
        q = return_input()
        q["page1"].update(depreciation_16a="344.00", other_deductions="29656.00")
        q["other_deductions"][1]["amount"] = "17656.00"
        w = q["allocation"]["workpaper"]
        q["net_income_analysis"]["limited"]["individual_passive"] = "80600"
        q["schedule_m1"]["net_income_per_books"] = "80600"
        q["depreciation"] = {"form4562_required": True, "form4562": form}
        with self.assertRaisesRegex(WorkpaperError, "line 12"):
            build(dict(q, net_income_analysis=return_input()["net_income_analysis"],
                       schedule_m1=return_input()["schedule_m1"]))
        w["schedule_k"]["12"] = m(400, "k-12")
        q["allocation"]["digest"] = digest(w)
        out = build(q)
        self.assertIn("line 12, section 179 expense deduction: 400.00", out["text"])
        self.assertIn("line 22, total depreciation: 344.00", out["text"])
        del q["depreciation"]
        q["page1"].update(depreciation_16a="0.00", other_deductions="30000.00")
        q["other_deductions"][1]["amount"] = "18000.00"
        self.assertIn("Schedule K line 12 (section 179 deduction) needs the Form 4562 that elects it.",
                      build(q)["open_items"])
        q["depreciation"] = {"form4562_required": False}
        with self.assertRaisesRegex(WorkpaperError, "Form 4562 is required"):
            build(q)

    def test_other_deductions_statement(self):
        q = return_input()
        self.assertIn("Statement for Form 1065 (2025), page 1, line 21", build(q)["text"])
        q["other_deductions"][0]["amount"] = "11000.00"
        with self.assertRaisesRegex(WorkpaperError, "line 21"):
            build(q)
        q = return_input()
        q["other_deductions"][0]["reported_elsewhere"] = True
        with self.assertRaises(ValueError):
            build(q)
        q = return_input()
        del q["other_deductions"]
        self.assertIn("Page 1 line 21 (other deductions) needs its itemized statement.", build(q)["open_items"])

    def test_entered_collectibles_and_section_1250_gain(self):
        q = return_input()
        q["schedule_k_other_lines"]["9b"] = "10"
        with self.assertRaises(WorkpaperError):
            build(q)
        q = return_input()
        q["capital_gain_detail"] = {"entered_by": "preparer", "partners": {
            "A": {"9b": "10.00", "9c": "0"}, "B": {"9b": "10.00", "9c": "0"}}}
        out = build(q)
        self.assertRegex(out["text"], r" 9b .*20\.00")
        self.assertTrue(any("lines 9b and 9c" in n for n in out["review_notes"]))
        q["capital_gain_detail"]["partners"]["B"]["9c"] = "-1"
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_schedules_b1_and_b2(self):
        q = return_input()
        q["schedule_b"]["answers"].update({"2b": True, "33": True, "33_schedule_b2_total": 2})
        del q["schedule_b"]["partnership_representative"]
        out = build(q)
        self.assertTrue(any("B-1" in p for p in out["open_parts"]))
        self.assertTrue(any("B-2" in p for p in out["open_parts"]))
        q["schedule_b1"] = {"entities": [], "individuals_or_estates": [
            {"name": "A", "owner_type": "individual", "identifying_number": None,
             "country_of_citizenship": "United States", "max_percent": "50"}]}
        q["schedule_b2"] = {"partners": [{"name": "A", "tin": "000-00-0001", "type": "I"},
                                         {"name": "B", "tin": "000-00-0002", "type": "I"}],
                            "s_corporation_shareholders": {}, "return_filed_on": "2026-03-16"}
        out = build(q)
        self.assertFalse(any("B-1" in p or "B-2" in p for p in out["open_parts"]))
        self.assertIn("SCHEDULE B-1 (Form 1065)", out["text"])

    def test_capital_gains_need_schedule_d(self):
        from tests.test_form1065_schedule_d import ZERO as DZERO, q as dq
        q = return_input()
        w = q["allocation"]["workpaper"]
        w["schedule_k"]["8"] = m(100, "k-8")
        w["schedule_k"]["9a"] = m(25, "k-9a")
        q["allocation"]["digest"] = digest(w)
        q["net_income_analysis"]["limited"]["individual_passive"] = "81125"
        q["schedule_m1"]["net_income_per_books"] = "81125"
        self.assertIn("Schedule D (Form 1065) (Capital Gains and Losses)", build(q)["open_parts"])
        x = dq(amounts=dict(DZERO, **{"5": "100.00", "14": "25.00"}))
        q["schedule_d"] = {"workpaper": x, "digest": digest(x)}
        self.assertNotIn("Schedule D (Form 1065) (Capital Gains and Losses)", build(q)["open_parts"])
        with self.assertRaisesRegex(WorkpaperError, "tax year must be the return's"):
            build(q, tax_year=2024)
        x24 = dict(x, tax_year=2024)
        q["schedule_d"] = {"workpaper": x24, "digest": digest(x24)}
        self.assertIn("Schedule D (Form 1065) 2024", build(q, tax_year=2024)["text"])

    def test_line_9b_from_schedule_d_collectibles(self):
        from tests.test_form1065_schedule_d import ZERO as DZERO, q as dq
        q = return_input()
        w = q["allocation"]["workpaper"]
        w["schedule_k"]["9a"] = m(25, "k-9a")
        q["allocation"]["digest"] = digest(w)
        q["net_income_analysis"]["limited"]["individual_passive"] = "81025"
        q["schedule_m1"]["net_income_per_books"] = "81025"
        x = dq(amounts=dict(DZERO, **{"14": "25.00"}),
               collectibles={"transactions": [], "line_8a": "0", "line_13": "0", "line_14": "20.00",
                             "lookthrough_gain": "0"})
        q["schedule_d"] = {"workpaper": x, "digest": digest(x)}
        self.assertIn("Schedule K line 9b (collectibles (28%) gain) is 20.00 from Schedule D; enter each "
                      "partner's share (K-1 box 9b) in capital_gain_detail.", build(q)["open_items"])
        q["capital_gain_detail"] = {"entered_by": "preparer", "partners": {
            "A": {"9b": "10.00", "9c": "0"}, "B": {"9b": "10.00", "9c": "0"}}}
        out = build(q)
        self.assertFalse(any(i.startswith("Schedule K line 9b") for i in out["open_items"]))
        q["capital_gain_detail"]["partners"]["B"]["9b"] = "9.99"
        with self.assertRaisesRegex(WorkpaperError, "20.00"):
            build(q)

    def test_self_employment_input_is_checked(self):
        q = return_input(general=True)
        q["self_employment"] = {"entered_by": "software", "partners": {}}
        with self.assertRaises(WorkpaperError):
            build(q)
        q["self_employment"] = {"entered_by": "preparer", "partners": {
            "A": {"A": "1", "B": "-1", "C": "0"}, "B": {"A": "1", "B": "0", "C": "0"}}}
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_page1_and_allocation_must_agree(self):
        q = return_input()
        q["page1"]["other_deductions"] = "30001.00"
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_header_partners_must_match(self):
        q = return_input()
        q["header"]["partners_during_year"] = ["A", "C"]
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_unbuilt_schedule_k_line_is_refused(self):
        q = return_input()
        q["schedule_k_other_lines"]["11"] = "5"
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_capital_tie_between_l_and_m2(self):
        q = return_input()
        q["schedule_m2"]["beginning"] = "19000"
        q["schedule_m2"]["net_income"] = "82000"
        out = build(q)
        self.assertIn("Schedule M-2 line 1 does not equal Schedule L line 21, column (b).", out["open_items"])

    def test_item_f_and_books_income_ties(self):
        q = return_input()
        q["header"]["F"] = "50000.00"
        self.assertIn("Item F (total assets) does not equal Schedule L line 14, column (d).", build(q)["open_items"])
        q = return_input()
        q["k1_parts"] = k1_parts()
        del q["item_l"]["B"]
        self.assertTrue(any(i.startswith("Item L (capital account) for B") for i in build(q)["open_items"]))
        q = return_input()
        q["schedule_m2"]["net_income"] = "80000"
        out = build(q)
        self.assertIn("Schedule M-2 line 3 does not equal Schedule M-1 line 9.", out["open_items"])
        self.assertFalse(out["ready_for_review"])
        q = return_input()
        q["item_l"]["B"] = dict(q["item_l"]["B"], withdrawals_distributions="25100", ending="25400")
        self.assertIn("Schedule M-2 line 9 does not equal the total of the partners' item L ending capital.",
                      build(q)["open_items"])


if __name__ == "__main__":
    unittest.main()


def k2k3(requests=()):
    return {"tax_year": 2025, "domestic_partnership": True, "qdd_partnership": False,
            "foreign_activity": {"none": True, "passive_category_only": None, "creditable_foreign_taxes": None,
                                 "on_payee_statement": None},
            "partners": [{"partner_id": p, "kind": "us_citizen", "facts": {}, "k1_furnished_date": "2026-03-10",
                          "notified_date": "2026-03-10", "source_id": "notice-" + p, "reviewed": True}
                         for p in ("A", "B")],
            "form1065_filing_date": "2026-03-14", "k3_requests": list(requests),
            "source_id": "k2k3-review", "reviewed": True}


def qbi_workpaper():
    w = {"tax_year": 2025, "partners": ["A", "B"], "lower_tier_items": [],
         "qualified_reit_dividends": None, "qualified_ptp_income": None, "source_id": "ws-199a", "reviewed": True,
         "businesses": [{"business_id": "consulting", "name": "Consulting", "sstb": True, "aggregation": None,
                         "qbi": "80000.00", "qbi_allocation": {"A": "1", "B": "1"}, "w2_wages": "40000.00",
                         "wage_expense_allocation": {"A": "1", "B": "1"}, "ubia": "0.00",
                         "year_end_depreciation_allocation": {"A": "1", "B": "1"},
                         "source_id": "tb-2025", "reviewed": True}]}
    return {"workpaper": w, "digest": digest(w)}


def k1_parts():
    def partner(pid, tin):
        half = {"profit": "50", "loss": "50", "capital": "50"}
        return {"partner_id": pid, "tin": tin, "tin_kind": "SSN", "name_address": f"Partner {pid}, 2 Main St",
                "general_partner": False, "foreign": False, "disregarded_entity": None,
                "entity_type": "Individual", "retirement_plan": False, "joined_during_year": False,
                "left_during_year": False, "percentages": {"beginning": half, "ending": half},
                "decrease_due_to": None,
                "liabilities": {c: {"nonrecourse": "0", "qualified_nonrecourse_financing": "0", "recourse": "0"}
                                for c in ("beginning", "ending")},
                "lower_tier_liabilities": False, "guaranteed_liabilities": False,
                "item_l_ending_capital": "25500"}
    return {"partnership": {"ein": "00-0000001", "name_address": "Example Partners LLC, 1 Main St",
                            "irs_center": "e-file", "ptp": False},
            "partners": [partner("A", "000-00-0001"), partner("B", "000-00-0002")],
            "items_m_n": {p: {"M": False, "N": {"beginning": "0", "ending": "0"}} for p in ("A", "B")}}


class ItemMAndBox20X(unittest.TestCase):
    # 2025 i1065 Item M (built-in gain or loss statement) and box 20 code X (payment obligations, item K3).
    def test_item_m_statement(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        q["k1_parts"]["items_m_n"]["A"]["M"] = True
        self.assertTrue(any(i.startswith("Item M is Yes for A") for i in build(q)["open_items"]))
        q["k1_parts"]["item_m_statements"] = {"A": [
            {"date_contributed": "2025-03-01", "description": "Warehouse", "fair_market_value": "90000",
             "adjusted_tax_basis": "60000"},
            {"date_contributed": "2025-05-01", "count": 12, "total_built_in_gain": "4000",
             "total_built_in_loss": "1500"}]}
        out = build(q)
        self.assertFalse(any(i.startswith("Item M") for i in out["open_items"]))
        rows = out["forms"]["k1_parts"]["item_m_statements"]["A"]
        self.assertEqual(rows[0]["built_in_gain_loss"], "30000.00")
        self.assertEqual((rows[1]["total_built_in_gain"], rows[1]["total_built_in_loss"]), ("4000.00", "1500.00"))
        for bad in ({"B": [rows[0]]},                                       # B answered item M No
                    {"A": [{"date_contributed": "2024-12-31", "description": "Land", "fair_market_value": "1",
                            "adjusted_tax_basis": "0"}]},
                    {"A": [{"date_contributed": "2025-05-01", "count": 10, "total_built_in_gain": "1",
                            "total_built_in_loss": "0"}]}):
            q["k1_parts"]["item_m_statements"] = bad
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                build(q)

    def test_box_20_code_x(self):
        q = return_input()
        q["k1_parts"] = k1_parts()
        q["k1_parts"]["partners"][0]["guaranteed_liabilities"] = True
        self.assertTrue(any(i.startswith("Item K3 is checked for A") for i in build(q)["open_items"]))
        # The instructions' Example 1: a $500 guarantee and a related person's $1,000 guarantee: 1,500.
        q["k1_parts"]["box_20x_statements"] = {"A": [
            {"obligation": "Guarantee of PS Liability 1", "obligor": "partner", "ending_balance": "500"},
            {"obligation": "Guarantee of PS Liability 2", "obligor": "related_person", "ending_balance": "1000"}]}
        out = build(q)
        self.assertFalse(any(i.startswith("Item K3") for i in out["open_items"]))
        x = out["forms"]["k1_parts"]["box_20x_statements"]["A"]
        self.assertEqual((x["code"], x["amount"], x["aggregate_ending_balance"]), ("X*", "STMT", "1500.00"))
        q["k1_parts"]["box_20x_statements"] = {"B": x["obligations"]}       # B's item K3 isn't checked
        with self.assertRaises(WorkpaperError):
            build(q)


class PartnershipRepresentative(unittest.TestCase):
    def test_missing_designation_is_open(self):
        q = return_input()
        del q["schedule_b"]["partnership_representative"]
        out = build(q)
        self.assertTrue(any("Designation of Partnership Representative" in i for i in out["open_items"]))
        self.assertFalse(out["can_file"])

    def test_designation_is_checked(self):
        q = return_input()
        out = build(q)
        self.assertFalse(any("Partnership Representative" in i for i in out["open_items"]))
        self.assertEqual(out["forms"]["schedule_b"]["partnership_representative"]["representative"]["state"], "IL")
        for change in ({"state": "Illinois"}, {"zip": "627"}, {"phone": "5555550100"}, {"city": " "}):
            bad = copy.deepcopy(q)
            bad["schedule_b"]["partnership_representative"]["representative"].update(change)
            with self.assertRaises(WorkpaperError, msg=str(change)):
                build(bad)

    def test_entity_needs_designated_individual(self):
        q = return_input()
        pr = q["schedule_b"]["partnership_representative"]
        pr.update(entity=True)
        pr["representative"].update(first_name="Example Holdings LLC", last_name=None)
        with self.assertRaises(WorkpaperError):
            build(q)
        pr["designated_individual"] = dict(pr["representative"], first_name="Lee", last_name="Sample")
        build(q)
        pr["entity"] = False
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_no_designation_after_electing_out(self):
        q = return_input()
        q["schedule_b"]["answers"].update({"33": True, "33_schedule_b2_total": 2})
        with self.assertRaises(WorkpaperError):
            build(q)


class Preparer(unittest.TestCase):
    def test_missing_preparer_is_open(self):
        q = return_input()
        del q["preparer"]
        self.assertTrue(any("who prepared the return" in i for i in build(q)["open_items"]))

    def test_self_prepared(self):
        q = return_input()
        q["preparer"] = {"paid_preparer": None, "irs_may_discuss": None}
        out = build(q)
        self.assertFalse(any("who prepared" in i for i in out["open_items"]))
        q["preparer"]["irs_may_discuss"] = True
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_preparer_checks(self):
        for change in ({"ptin": "000-00-0001"}, {"firm_ein": "000000003"}, {"phone": "5555550101"},
                       {"name": ""}, {"self_employed": "no"}, {"firm_ein": None}):
            q = return_input()
            q["preparer"]["paid_preparer"].update(change)
            with self.assertRaises(WorkpaperError, msg=str(change)):
                build(q)
        q = return_input()
        q["preparer"]["paid_preparer"].update(self_employed=True, firm_ein=None)
        self.assertIsNone(build(q)["forms"]["preparer"]["paid_preparer"]["firm_ein"])


class Section199AInTheReturn(unittest.TestCase):
    def test_statement_closes_box_20(self):
        q = return_input()
        q["section_199a"] = qbi_workpaper()
        q["k1_parts"] = k1_parts()
        q["k2k3_exception"] = k2k3()
        out = build(q)
        self.assertTrue(out["complete"], out["open_parts"])
        self.assertEqual(out["open_items"], [])
        self.assertTrue(out["ready_for_review"])
        self.assertFalse(out["can_file"])
        self.assertRegex(out["text"], r"20Z  Box 20, code Z: Section 199A information\s+STMT")
        self.assertIn("Section 199A information for partner B", out["text"])
        self.assertIn("16b [X] Check this box if you qualified for an exception to filing Schedule K-2", out["text"])
        self.assertIn("QBI 40000.00", out["text"])
        self.assertIn("Schedule K-1 Parts I and II for partner A", out["text"])
        self.assertIn("M  Did the partner contribute property with a built-in gain (loss)?  No", out["text"])

    def test_statement_for_2024(self):
        q = return_input()
        w = dict(qbi_workpaper()["workpaper"], tax_year=2024)
        q["section_199a"] = {"workpaper": w, "digest": digest(w)}
        self.assertIn("Section 199A information for partner B (tax year 2024)", build(q, tax_year=2024)["text"])
        with self.assertRaisesRegex(WorkpaperError, "tax year must be the return's"):
            build(q)

    def test_missing_parts_1_2_is_open(self):
        q = return_input()
        q["section_199a"] = qbi_workpaper()
        q["k2k3_exception"] = k2k3()
        out = build(q)
        self.assertEqual(len(out["open_items"]), 1)
        self.assertIn("Parts I and II", out["open_items"][0])

    def test_k2k3_requirement(self):
        q = return_input()
        q["section_199a"] = qbi_workpaper()
        q["k1_parts"] = k1_parts()
        out = build(q)
        self.assertTrue(any("K-2 and K-3" in i for i in out["open_items"]))
        self.assertFalse(out["complete"])  # K-1 box 16 not decided
        q["k2k3_exception"] = k2k3([{"partner_id": "A", "request_date": "2026-02-01",
                                     "source_id": "req", "reviewed": True}])
        out = build(q)
        self.assertTrue(any("must be filed" in i for i in out["open_items"]))

    def test_k2_parts_figured_in_the_return(self):
        q = return_input()
        q["section_199a"] = qbi_workpaper()
        q["k1_parts"] = k1_parts()
        q["k2k3_exception"] = k2k3([{"partner_id": "A", "request_date": "2026-02-01",
                                     "source_id": "req", "reviewed": True}])
        half = {"numerator": 1, "denominator": 2}
        q["k2"] = {"shares": {"A": half, "B": half},
                   "part2": {"items": [{"line": "2", "column": "d", "amount": "10000.00", "country": "AA"},
                                       {"line": "1", "column": "a", "amount": "30000.00", "country": "US"},
                                       {"line": "25", "column": "a", "amount": "5000.01"}]},
                   "part3_section4": {"taxes": {"method": "paid", "line1": [
                       {"country": "AA", "type": "OTHR", "amounts": {"e_foreign": "1000.00"}}]}}}
        out = build(q)
        self.assertFalse(any("must be filed" in i for i in out["open_items"]))
        parts = out["forms"]["k2_k3"]
        self.assertEqual(parts["part2"]["k2"]["lines"]["55"]["total"]["g"], Decimal("34999.99"))
        self.assertEqual([parts["part2"]["k3"][p]["lines"]["54"]["total"]["a"] for p in "AB"],
                         [Decimal("2500.01"), Decimal("2500.00")])
        self.assertEqual(parts["part3_section4"]["k3"]["B"]["line1"]["total"]["g"], Decimal("500.00"))
        q["k2"]["shares"] = {"A": {"numerator": 1, "denominator": 1}}
        with self.assertRaisesRegex(WorkpaperError, "allocation's partners"):
            build(q)
        q["k2"]["part10"] = {"items": [{"section": "1", "line": "1", "description": None, "a": "800.00",
                                        "b": "0.00", "c": "800.00", "d": "0.00", "e": "0.00", "f": "0.00",
                                        "g": "0.00"}],
                             "recipients": {"B": {"rental_ecie_election": False}}}
        # Without shares, each partner's K-3 share is the allocation's own fraction (here one half).
        del q["k2"]["shares"]
        parts = build(q)["forms"]["k2_k3"]
        self.assertEqual([parts["part2"]["k3"][p]["lines"]["54"]["total"]["a"] for p in "AB"],
                         [Decimal("2500.01"), Decimal("2500.00")])
        # Part X goes to the foreign partner B only; B's half of 800 of U.S. source ECI.
        self.assertEqual(parts["part10"]["k3"]["B"]["21"]["c"], Decimal("400.00"))
        self.assertEqual(parts["part10"]["no_part_x"], ["A"])
        # Part XIII is K-3 only: B, a foreign individual, sold its interest.
        q["k2"]["part13"] = {"B": [{"transfer_date": "2025-11-30", "percent": "50", "interest_type": "capital",
                                    "corporate_transferor": False, "subject_to_864c8": True,
                                    "assets": [{"name": "Equipment", "section_751": True, "share": "900.00",
                                                "eci_share": "900.00", "collectible": "0.00",
                                                "unrecaptured_1250": "0.00"}]}]}
        self.assertEqual(build(q)["forms"]["k2_k3"]["part13"]["B"][0]["lines"]["2"], Decimal("900.00"))

    def test_k2_part4_figured_in_the_return(self):
        q = return_input()
        q["section_199a"] = qbi_workpaper()
        q["k1_parts"] = k1_parts()
        q["k2k3_exception"] = k2k3([{"partner_id": "A", "request_date": "2026-02-01",
                                     "source_id": "req", "reviewed": True}])
        half = {"numerator": 1, "denominator": 2}
        part4 = part4_inputs()
        part4.pop("shares")
        part4["partner_kinds"] = {"A": "domestic_corporation", "B": "individual"}
        part4["partner_qbai_specific"] = {"A": "0.00"}
        q["k2"] = {"shares": {"A": half, "B": half}, "part4": part4}
        out = build(q)
        parts = out["forms"]["k2_k3"]
        self.assertEqual(parts["part4"]["k2"]["section1"]["8"], Decimal("1000.00"))
        self.assertEqual(parts["part4"]["k3"]["A"]["8"], Decimal("500.00"))
        self.assertTrue(any("Part IV line 14" in n for n in out["review_notes"]))
        del q["k2"]["part4"]["reviewed"]
        with self.assertRaisesRegex(WorkpaperError, "k2 part4 needs"):
            build(q)

    def test_k2_parts_5_and_6_figured_in_the_return(self):
        q = return_input()
        q["section_199a"] = qbi_workpaper()
        q["k1_parts"] = k1_parts()
        q["k2k3_exception"] = k2k3([{"partner_id": "A", "request_date": "2026-02-01",
                                     "source_id": "req", "reviewed": True}])
        half = {"numerator": 1, "denominator": 2}
        q["k2"] = {"shares": {"A": half, "B": half},
                   "part5": {"reviewed": True, "pfic_as_to_partner": {"A": False, "B": False},
                             "rows": [{"name": "Foreign Co", "id": "98-1234567", "date": "20250630",
                                       "currency": "EUR", "e": "1000.00", "f": "800.00", "g": "1.25",
                                       "j_qualified": True}]},
                   "part6": {"reviewed": True, "separate_category": "GENERAL", "us_source": False,
                             "cfcs": [{"name": "CFC One", "id": "98-0000001", "tax_year_end": "20251231",
                                        "columns": {"d": "0.00", "e": "100.00", "f": "0.00", "g": "400.00",
                                                    "h": "0.00", "i": "0.00", "j": "0.00", "k": "0.00",
                                                    "l": "0.00", "m": "0.00", "n": "0.00"}}]}}
        out = build(q)
        parts = out["forms"]["k2_k3"]
        self.assertEqual((parts["part5"]["k2"]["total_h"], parts["part5"]["k2"]["total_i"]),
                         (Decimal("1250.00"), Decimal("1000.00")))
        self.assertEqual([parts["part5"]["k3"][p]["qualified_dividends"] for p in "AB"],
                         [Decimal("500.00"), Decimal("500.00")])
        self.assertEqual(parts["part6"]["k2"]["line1_total"]["g"], Decimal("400.00"))
        self.assertEqual([parts["part6"]["k3"][p]["line1_total"]["e"] for p in "AB"],
                         [Decimal("50.00"), Decimal("50.00")])

    def test_k2_part3_factors_figured_in_the_return(self):
        q = return_input()
        q["section_199a"] = qbi_workpaper()
        q["k1_parts"] = k1_parts()
        q["k2k3_exception"] = k2k3([{"partner_id": "A", "request_date": "2026-02-01",
                                     "source_id": "req", "reviewed": True}])
        half = {"numerator": 1, "denominator": 2}
        cols = {c: "0.00" for c in "abcdef"}
        q["k2"] = {"shares": {"A": half, "B": half},
                   "part2": {"items": [{"line": "32", "column": "a", "amount": "40.00",
                                       "sic": "3571"}]},
                   "part3_factors": {
                       "reviewed": True,
                       "gross_receipts": [{"sic": "3571", "columns": {**cols, "a": "100.00"}}],
                       "rd_us": [{"sic": "3571", "columns": {**cols, "a": "40.00"}}],
                       "rd_foreign": [], "part2_line32_total": "40.00",
                       "section2": {c: {k: ("100.00" if c == "a" and k == "1" else "0.00")
                                        for k in ("1", "2", "3", "4", "5", "6b", "6c", "6d", "7", "8")}
                                    for c in "abcdef"},
                       "section3": {c: {k: ("10.00" if c == "a" and k == "1" else "0.00")
                                        for k in ("1", "2", "3", "4")} for c in "abcde"},
                       "section5": {"positive": {c: ("5.00" if c == "a" else "0.00") for c in "abcdefg"},
                                    "negative": {c: "0.00" for c in "abcdefg"}}}}
        out = build(q)
        factors = out["forms"]["k2_k3"]["part3_factors"]
        self.assertEqual(factors["k2"]["section1"]["line2_total"], Decimal("40.00"))
        self.assertEqual(factors["k2"]["section2"]["total"]["6a"], Decimal("100.00"))
        self.assertEqual(factors["k2"]["section5"]["1"]["h"], Decimal("5.00"))
        self.assertEqual(factors["k3"]["A"]["section2"]["total"]["6a"], Decimal("50.00"))
        self.assertEqual(factors["k3"]["B"]["section5"]["1"]["h"], Decimal("2.50"))
        q["k2"]["part3_factors"]["part2_line32_total"] = "41.00"
        with self.assertRaisesRegex(WorkpaperError, "line 32"):
            build(q)

    def test_parts_must_tie(self):
        for change in ("ein", "liability", "capital", "partner"):
            q = return_input()
            q["k1_parts"] = parts = k1_parts()
            if change == "ein":
                parts["partnership"]["ein"] = "00-0000002"
            elif change == "liability":
                parts["partners"][0]["liabilities"]["ending"]["recourse"] = "10"
            elif change == "capital":
                parts["partners"][0]["item_l_ending_capital"] = "25000"
            else:
                parts["partners"][1]["partner_id"] = "C"
            with self.assertRaises(WorkpaperError, msg=change):
                build(q)

    def test_statement_partners_must_match(self):
        q = return_input()
        w = qbi_workpaper()["workpaper"]
        w["partners"] = ["A", "C"]
        for b in w["businesses"]:
            for k in ("qbi_allocation", "wage_expense_allocation", "year_end_depreciation_allocation"):
                b[k] = {"A": "1", "C": "1"}
        q["section_199a"] = {"workpaper": w, "digest": digest(w)}
        with self.assertRaises(WorkpaperError):
            build(q)


class NoneReported(unittest.TestCase):
    def test_none_prints_and_counts_as_present(self):
        from taxora.form1065_chain_print import build_k1_print
        from taxora.form1065_print import render_text
        model = build_k1_print({"1": "10"}, none_reported=["14"])
        self.assertRegex(render_text(model), r"14  Self-employment earnings \(loss\)\s+none")

    def test_box_with_entries_cannot_be_none(self):
        from taxora.form1065_chain_print import build_k1_print
        with self.assertRaises(ValueError):
            build_k1_print({"13A": "10"}, none_reported=["13"])
        with self.assertRaises(ValueError):
            build_k1_print({"1": "10"}, none_reported=["1"])


class ReturnCommand(unittest.TestCase):
    def test_cli_prints_set_and_gates(self):
        import contextlib, io, json, tempfile
        from pathlib import Path
        from taxora.__main__ import main
        q = return_input()
        q["section_199a"] = qbi_workpaper()
        q["k1_parts"] = k1_parts()
        q["k2k3_exception"] = k2k3()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "return.json"
            path.write_text(json.dumps(q))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main(["--form1065-return", str(path), "--review-digest", digest(q)])
            self.assertEqual(code, 0)
            self.assertIn("ready for review: yes", out.getvalue())
            self.assertIn("can file: no", out.getvalue())
            err = io.StringIO()
            with contextlib.redirect_stdout(err), contextlib.redirect_stderr(err):
                code = main(["--form1065-return", str(path), "--review-digest", "0" * 64])
            self.assertNotEqual(code, 0)


class InvestmentIncome(unittest.TestCase):
    # 2025 i1065 p. 51: line 20a is the investment income included on Schedule K lines 5, 6a, 7, 11.
    def test_computed_from_portfolio_lines(self):
        q = return_input()
        del q["investment_income"]
        r = build(q)
        self.assertFalse(any("20a" in i for i in r["open_items"]))
        self.assertRegex(r["text"], r"20a  Investment income\s+1000\.00")
        self.assertRegex(r["text"], r"20A  Box 20, code A: Investment income\s+500\.00")
        self.assertNotRegex(r["text"], r"20B  Box 20, code B")
        self.assertTrue(any("lines 5, 6a and 7" in n for n in r["review_notes"]))

    def test_entered_amounts_must_agree(self):
        build(return_input())  # the entered 500/0 per partner agrees
        for bad in ({"entered_by": "computed", "partners": {}},
                    {"entered_by": "preparer", "partners": {"A": {"20A": "1", "20B": "0"}}},
                    {"entered_by": "preparer", "partners": {o: {"20A": "500", "20B": "40"} for o in "AB"}},
                    {"entered_by": "preparer", "partners": {o: {"20A": "-1", "20B": "0"} for o in "AB"}},
                    {"entered_by": "preparer", "partners": {o: {"20A": "501", "20B": "0"} for o in "AB"}}):
            q = return_input()
            q["investment_income"] = bad
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                build(q)


    def test_entered_amount_can_be_less_than_the_share(self):
        # Not every dollar of line 5 interest is investment income (i1065 p. 51, line 20a).
        q = return_input()
        q["investment_income"]["partners"] = {o: {"20A": "200", "20B": "0"} for o in "AB"}
        r = build(q)
        self.assertRegex(r["text"], r"20a  Investment income\s+400\.00")
        self.assertRegex(r["text"], r"20A  Box 20, code A: Investment income\s+200\.00")


def amt_items(f="0", kind=None, **extra):
    row = {"17B": "-10", "17C": "20", "17D": "0", "17E": "0", "17F": f}
    row.update(extra)
    return {"entered_by": "preparer", "other_items_type": kind, "partners": {o: dict(row) for o in "AB"}}


class AmtItems(unittest.TestCase):
    # 2025 i1065 lines 17b-17f; 17f needs a statement of the item's type.
    def test_entered_items_reach_schedule_k_and_k1s(self):
        q = return_input()
        q["amt_items"] = amt_items(f="-5", kind="Pre-1987 real property depreciation")
        r = build(q)
        k = r["forms"]["schedule_k"]["values"]
        self.assertEqual((k["17b"], k["17c"], k["17f"]), (Decimal("-20"), Decimal("40"), Decimal("-10")))
        rows = {x.line: x.amount for x in r["forms"]["k1s"]["A"].rows}
        self.assertEqual((rows["17B"], rows["17C"], rows["17F"]), (Decimal("-10"), Decimal("20"), Decimal("-5")))
        self.assertEqual(r["forms"]["amt_other_type"], "Pre-1987 real property depreciation")
        self.assertTrue(any("17b-17f" in n for n in r["review_notes"]))

    def test_rejected_inputs(self):
        for bad in (amt_items(f="-5"),                        # 17f without its type
                    amt_items(kind="Something"),              # a type with no 17f
                    amt_items(**{"17D": "5"}),                # 17d without the oil and gas / geothermal split
                    {"entered_by": "preparer", "partners": {}}):
            q = return_input()
            q["amt_items"] = bad
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                build(q)


class OilGasGeothermal(unittest.TestCase):
    # 2025 i1065 lines 17d and 17e: separate amounts for oil and gas properties and geothermal deposits.
    def test_codes_d_and_e_with_their_statement(self):
        q = return_input()
        q["amt_items"] = amt_items(**{"17D": "500", "17E": "120"})
        split = {"oil_gas": {"gross_income": "300", "deductions": "100"},
                 "geothermal": {"gross_income": "200", "deductions": "20"}}
        q["amt_items"]["oil_gas_geothermal"] = {"A": split, "B": split}
        r = build(q)
        k = r["forms"]["schedule_k"]["values"]
        self.assertEqual((k["17d"], k["17e"]), (Decimal("1000"), Decimal("240")))
        self.assertEqual(r["forms"]["amt_oil_gas_geothermal"]["A"]["geothermal"]["gross_income"], Decimal("200"))
        q["amt_items"]["oil_gas_geothermal"]["B"] = dict(split, geothermal={"gross_income": "199", "deductions": "20"})
        with self.assertRaisesRegex(WorkpaperError, "add up"):
            build(q)


class AmtDepreciation(unittest.TestCase):
    def depreciating(self):
        from tests.test_hoa_4562 import inventory
        q = return_input()
        q["page1"].update(depreciation_16a="552.00", other_deductions="29448.00")
        q["other_deductions"][1]["amount"] = "17448.00"
        q["depreciation"] = {"form4562_required": True, "form4562": inventory()}
        return q

    def test_depreciation_needs_line_17a(self):
        out = build(self.depreciating())
        self.assertTrue(any(i.startswith("Schedule K line 17a") for i in out["open_items"]))
        self.assertFalse(any(i.startswith("Schedule K line 17a") for i in build(return_input())["open_items"]))

    def test_entered_adjustment_prints(self):
        q = self.depreciating()
        q["amt_depreciation"] = {"entered_by": "preparer", "partners": {"A": {"17A": "-40"}, "B": {"17A": "-40"}}}
        out = build(q)
        self.assertFalse(any(i.startswith("Schedule K line 17a") for i in out["open_items"]))
        self.assertRegex(out["text"], r"17a  Post-1986 depreciation adjustment\s+-80\.00")
        self.assertRegex(out["text"], r"17A  Box 17, code A: Post-1986 depreciation adjustment\s+-40\.00")
        q["amt_depreciation"]["partners"] = {o: {"17A": "0"} for o in "AB"}
        out = build(q)
        self.assertRegex(out["text"], r"17  Alternative minimum tax \(AMT\) items\s+none")
        self.assertFalse(any(i.startswith("Schedule K line 17a") for i in out["open_items"]))

    def test_asset_list_figures_line_17a(self):
        # 5-year half-year property placed in service in 2023, basis 10,000: regular 19.20% = 1,920.00,
        # AMT 150% DB 17.85% (Pub. 946 Table A-14) = 1,785.00, line 17a 135.00.
        q = self.depreciating()
        q["amt_depreciation_assets"] = {"short_year": False, "disposals": False, "reviewed": True, "assets": [
            {"asset_id": "Mower", "placed_in_service_year": 2023, "basis": "10000.00", "regular_method": "200DB",
             "recovery_years": 5, "convention": "half_year", "section_1250": False,
             "special_allowance": "not_eligible"}]}
        out = build(q)
        self.assertIn("Schedule K line 17a (post-1986 depreciation adjustment) is 135.00 from the asset list; "
                      "enter each partner's share (K-1 box 17 code A) as amt_depreciation.", out["open_items"])
        q["amt_depreciation"] = {"entered_by": "preparer", "partners": {"A": {"17A": "67.50"}, "B": {"17A": "67.50"}}}
        out = build(q)
        self.assertFalse(any(i.startswith("Schedule K line 17a") for i in out["open_items"]))
        self.assertTrue(any("matches the asset list" in n for n in out["review_notes"]))
        q["amt_depreciation"]["partners"]["B"]["17A"] = "67.49"
        with self.assertRaisesRegex(WorkpaperError, "135.00"):
            build(q)
        q["amt_depreciation_assets"]["reviewed"] = False
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_asset_list_2024(self):
        # The same 2023 mower in 2024 (recovery year 2): regular 32.00% = 3,200.00, AMT 25.50% (Pub. 946 Tables A-1
        # and A-14) = 2,550.00, line 17a 650.00. The 2024 i1065 line 17a text is the same as 2025's.
        q = return_input()
        q["depreciation"] = {"form4562_required": False}
        q["amt_depreciation_assets"] = {"short_year": False, "disposals": False, "reviewed": True, "assets": [
            {"asset_id": "Mower", "placed_in_service_year": 2023, "basis": "10000.00", "regular_method": "200DB",
             "recovery_years": 5, "convention": "half_year", "section_1250": False,
             "special_allowance": "not_eligible"}]}
        out = build(q, tax_year=2024)
        self.assertTrue(any("is 650.00 from the asset list" in i for i in out["open_items"]))


class Section1231(unittest.TestCase):
    def test_schedule_k_line_10_ties_to_form_4797_line_7(self):
        q = return_input()
        w = q["allocation"]["workpaper"]
        w["schedule_k"]["10"] = m(3000, "k-10")
        q["allocation"]["digest"] = digest(w)
        q["net_income_analysis"]["limited"]["individual_passive"] = "84000"
        q["schedule_m1"]["net_income_per_books"] = "84000"
        self.assertIn("Schedule K line 10 (net section 1231 gain or loss) needs the Form 4797 that reports it.",
                      build(q)["open_items"])
        # 5000 proceeds + 1000 depreciation - 3000 cost = 3000 on line 7; not on page 1 line 6.
        q["page1"]["form4797_inputs"] = {"part1": [{"proceeds": "5000", "cost": "3000", "depreciation": "1000"}]}
        out = build(q)
        self.assertFalse(any(i.startswith("Schedule K line 10") for i in out["open_items"]))
        self.assertRegex(out["text"], r"\n   6  Net gain \(loss\) from Form 4797.*\s0\.00\n")
        q["page1"]["form4797_inputs"]["part1"][0]["proceeds"] = "4000"
        with self.assertRaisesRegex(WorkpaperError, "line 10"):
            build(q)


class DeemedDistributions(unittest.TestCase):
    def test_box_19_code_d_is_on_line_19a(self):
        # 2025 i1065 p. 50: line 19a combines codes A, D and F.
        from taxora.form1065_return import OTHER_LINES, schedule_k_from_allocation
        result = {"schedule_k_candidates": {"1": "80000.00", "19A": "50000.00", "19D": "6000.00"}}
        model, notes = schedule_k_from_allocation(result, dict.fromkeys(OTHER_LINES, "0"))
        self.assertEqual(notes, [])
        self.assertEqual(str(model["values"]["19a"]), "56000.00")


class CodedLines(unittest.TestCase):
    """Schedule K lines 11, 13b, 13e, 20b and 21 shared out by the 50/50 allocation fraction
    (2025 i1065 Schedule K lines 11, 13b, 13e, 20a-20b and 21 code lists). The amounts net to
    zero (1,000.01 - 300 - 600 - 100.01), so the analysis, M-1, M-2 and item L stay the same."""

    def coded(self):
        q = return_input()
        q["coded_lines"] = {"11": {"A": "1000.01"}, "13b": {"C": "300"}, "13e": {"L": "600"},
                            "20b": {"B": "100"}, "21": {"": "100.01"}}
        q["investment_income"]["partners"] = {o: {"20A": "500", "20B": "50"} for o in "AB"}
        return q

    def test_shared_to_the_cent(self):
        r = build(self.coded())
        k = r["schedule_k"]["values"] if "schedule_k" in r else None
        text = r["text"]
        for pattern in (r"11  Other income \(loss\)[^\n]*1000\.01", r"13b  Noncash contributions\s+300\.00",
                        r"13e  Other deductions[^\n]*600\.00", r"20b  Investment expenses\s+100\.00",
                        r"21  Total foreign taxes paid or accrued\s+100\.01"):
            self.assertRegex(text, pattern)
        # Partner A takes the odd cent of line 11 and of line 21 (largest remainder, ties by id).
        self.assertRegex(text, r"11A  Box 11, code A[^\n]*500\.01")
        self.assertRegex(text, r"11A  Box 11, code A[^\n]*500\.00")
        self.assertRegex(text, r"13C  Box 13, code C[^\n]*150\.00")
        self.assertRegex(text, r"13L  Box 13, code L[^\n]*300\.00")
        self.assertRegex(text, r"20B  Box 20, code B[^\n]*50\.00")
        self.assertEqual(r["page1_line23"], "80000.00")
        del k

    def test_investment_income_counts_line_11_code_a(self):
        q = self.coded()
        q["investment_income"]["partners"] = {"A": {"20A": "1000.01", "20B": "50"},
                                               "B": {"20A": "1000.00", "20B": "50"}}
        self.assertRegex(build(q)["text"], r"20a  Investment income\s+2000\.01")
        q["investment_income"]["partners"]["B"]["20A"] = "1000.01"
        with self.assertRaises(WorkpaperError):
            build(q)

    def test_schedule_k_line_15_credits(self):
        # 2025 i1065 lines 15a-15f: 15a is box 15 code C, 15f takes code M (research credit).
        q = return_input()
        q["coded_lines"] = {"15a": {"C": "1000"}, "15f": {"M": "400.01"}}
        r = build(q)
        k = r["forms"]["schedule_k"]["values"]
        self.assertEqual((k["15a"], k["15f"]), (Decimal("1000.00"), Decimal("400.01")))
        rows = {x.line: x.amount for x in r["forms"]["k1s"]["A"].rows}
        self.assertEqual((rows["15C"], rows["15M"]), (Decimal("500.00"), Decimal("200.01")))
        self.assertEqual(r["page1_line23"], "80000.00")
        self.assertRegex(r["text"], r"15f  Other credits[^\n]*Credit for increasing research activities")
        q["coded_lines"] = {"15d": {"F": [{"type": "Low-income housing credit (state)", "amount": "300"},
                                          {"type": "Energy credit", "amount": "100"}]}}
        r = build(q)
        self.assertEqual(r["forms"]["schedule_k"]["values"]["15d"], Decimal("400.00"))
        self.assertRegex(r["text"], r"15d  Other rental real estate credits[^\n]*See statement")
        st = r["forms"]["typed_code_statements"]["A"][0]
        self.assertEqual((st["box"], st["code"], st["entry"]), ("15", "F*", "STMT"))
        self.assertEqual([t["amount"] for t in st["types"]], ["150.00", "50.00"])
        for bad in ({"15a": {"D": "1"}}, {"15f": {"C": "1"}}, {"15c": {"E": "-1"}}, {"15d": {"F": "400"}},
                    {"15a": {"C": [{"type": "x", "amount": "1"}]}}, {"15d": {"F": [{"type": " ", "amount": "1"}]}}):
            q["coded_lines"] = bad
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                build(q)

    def test_special_allocation_of_a_coded_amount(self):
        # The agreement gives all of the line 13e code L deduction to partner A; line 11 still 50/50.
        q = self.coded()
        q["coded_lines"]["13e"] = {"L": {"amount": "600", "units": {"A": 1}, "agreement_source_id": "lpa-4.2",
                                         "reviewed": True}}
        r = build(q)
        self.assertRegex(r["text"], r"13e  Other deductions[^\n]*600\.00")
        self.assertEqual([x.amount for x in r["forms"]["k1s"]["A"].rows if x.line == "13L"], [Decimal("600.00")])
        self.assertEqual([x.amount for x in r["forms"]["k1s"]["B"].rows if x.line == "13L"], [])
        for bad in ({"amount": "600", "units": {"A": 1}, "agreement_source_id": "lpa", "reviewed": False},
                    {"amount": "600", "units": {"Z": 1}, "agreement_source_id": "lpa", "reviewed": True},
                    {"amount": "600", "units": {"A": 0}, "agreement_source_id": "lpa", "reviewed": True},
                    {"amount": "600", "units": {"A": 1}, "agreement_source_id": " ", "reviewed": True},
                    {"amount": "600", "units": {"A": 1}}):
            q["coded_lines"]["13e"] = {"L": bad}
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                build(q)

    def test_interim_closing_segments(self):
        # Regulations 1.706-4: each segment's items follow its own books, shared by that segment's
        # units. Segment 1 is A 60 / B 40, segment 2 is A 40 / B 40 / C 20.
        from taxora.form1065_return import _coded_lines
        from tests.test_partnership_interim_closing import interim_fixture, run
        result = run(interim_fixture())
        q = {"coded_lines": {"by_segment": [
            {"start": "2025-01-01", "lines": {"13e": {"L": "100.01"}}},
            {"start": "2025-07-01", "lines": {"13e": {"L": "200.00"}, "11": {"A": "-50.00"}}}]}}
        totals, per = _coded_lines(q, result, {"A", "B", "C"})
        self.assertEqual(totals, {"13e": Decimal("300.01"), "11": Decimal("-50.00")})
        # 13e: A 60.01 + 80.00, B 40.00 + 80.00, C 40.00; line 11: A -20, B -20, C -10.
        self.assertEqual([per[p].get("13L") for p in "ABC"], [Decimal("140.01"), Decimal("120.00"), Decimal("40.00")])
        self.assertEqual([per[p].get("11A") for p in "ABC"], [Decimal("-20.00"), Decimal("-20.00"), Decimal("-10.00")])
        special = {"by_segment": [
            {"start": "2025-01-01", "lines": {}},
            {"start": "2025-07-01", "lines": {"13e": {"L": {"amount": "90", "units": {"B": 1, "C": 2},
                                                             "agreement_source_id": "lpa", "reviewed": True}}}}]}
        totals, per = _coded_lines({"coded_lines": special}, result, {"A", "B", "C"})
        self.assertEqual([per[p].get("13L") for p in "ABC"], [None, Decimal("30.00"), Decimal("60.00")])
        special["by_segment"][0]["lines"] = {"13e": {"L": {"amount": "90", "units": {"C": 1},
                                                           "agreement_source_id": "lpa", "reviewed": True}}}
        with self.assertRaises(WorkpaperError):   # C held no interest in the first segment
            _coded_lines({"coded_lines": special}, result, {"A", "B", "C"})
        for bad in ({"13e": {"L": "1"}},
                    {"by_segment": [{"start": "2025-01-01", "lines": {}}]},
                    {"by_segment": [{"start": "2025-07-01", "lines": {}}, {"start": "2025-01-01", "lines": {}}]},
                    {"by_segment": [{"start": "2025-01-01", "lines": {"12": {"": "1"}}},
                                    {"start": "2025-07-01", "lines": {}}]}):
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                _coded_lines({"coded_lines": bad}, result, {"A", "B", "C"})

    def test_refusals(self):
        for bad in ({"12": {"": "1"}}, {"11": {"X": "1"}}, {"13e": {"Q": "1"}}, {"13b": {"C": "-1"}},
                    {"11": {}}, {"20b": {"A": "1"}}):
            q = return_input()
            q["coded_lines"] = bad
            with self.subTest(bad=bad), self.assertRaises(WorkpaperError):
                build(q)
        q = self.coded()
        q["schedule_k_other_lines"]["11"] = "1000.01"
        with self.assertRaises(WorkpaperError):
            build(q)
        q = self.coded()
        q["investment_income"]["partners"] = {o: {"20A": "500", "20B": "0"} for o in "AB"}
        with self.assertRaises(WorkpaperError):
            build(q)


class PropertyDistributions(unittest.TestCase):
    """Schedule K line 19b and K-1 box 19 code C at the partnership's adjusted basis (2025 i1065
    line 19b). Land with a 6,000 basis goes to partner A: M-2 line 7, item L and Schedule L follow."""

    def with_land(self, codes=True):
        from taxora.partnership_workpapers import PROPERTY_SCOPE_KEY
        q = return_input()
        w = q["allocation"]["workpaper"]
        w["scope"] = {(PROPERTY_SCOPE_KEY if k == "cash_only_nonliquidating_transactions" else k): True
                      for k in w["scope"]}
        w["property_distributions"] = [{"distribution_id": "pd-1", "owner_id": "A", "date": "2025-12-31",
                                        "property_id": "land-1", "partnership_basis": "6000",
                                        "fair_market_value": "9000", "source_id": "deed-1", "reviewed": True}]
        q["allocation"]["digest"] = digest(w)
        q["schedule_m2"]["distributions_property"] = "6000"
        q["schedule_l"]["end"] = period("45000", "45000")
        q["header"]["F"] = "45000.00"
        q["item_l"]["A"] = dict(item_l("A"), withdrawals_distributions="31000", ending="19500")
        if codes:
            q["property_distributions_codes"] = {"code": "C", "no_services_code_g": True,
                                                 "basis_includes_732d_734b_743b": True}
        return q

    def test_line_19b_and_box_19c(self):
        r = build(self.with_land())
        self.assertRegex(r["text"], r"19b  Distributions of other property\s+6000\.00")
        self.assertRegex(r["text"], r"19C  Box 19, code C: Other property\s+6000\.00")
        self.assertEqual(len(re.findall(r"19C  Box 19, code C", r["text"])), 1)

    def test_codes_needed(self):
        with self.assertRaises(WorkpaperError):
            build(self.with_land(codes=False))
        q = return_input()
        q["property_distributions_codes"] = {"code": "C", "no_services_code_g": True,
                                             "basis_includes_732d_734b_743b": True}
        with self.assertRaises(WorkpaperError):
            build(q)


class Line4Routing(unittest.TestCase):
    """Page 1 line 4 sources whose amounts go elsewhere (2025 i1065, page 1 line 4): a PTP's
    ordinary income goes on Schedule K line 11 code ZZ and rental real estate income (loss) on
    Form 8825 line 22a. Line 4 itself stays 0, so the rest of the return doesn't move."""

    def routed(self, coded=None):
        q = return_input()
        src = {"address": "1 Main St, Austin, TX 78701", "entity_kind": "partnership",
               "period_end": "2025-12-31", "portfolio_income_loss": "0.00", "basis_limit_reviewed": True}
        q["page1"]["other_pass_through_inputs"] = {
            "return_period_start": "2025-01-01", "return_period_end": "2025-12-31",
            "sources": [dict(src, name="Listed Fund LP", ein="98-7654321", is_ptp=True,
                             ordinary_income_loss="400.00", rental_activity_income_loss="0.00"),
                        dict(src, name="Rental Partners LP", ein="12-3456789", is_ptp=False,
                             ordinary_income_loss="0.00", rental_activity_income_loss="-250.00",
                             rental_kind="real_estate")]}
        if coded is not None:
            q["coded_lines"] = coded
        return q

    def test_unmatched_routes_listed(self):
        items = build(self.routed())["open_items"]
        self.assertTrue(any("$400.00 of PTP" in i and "no line 11 code ZZ" in i for i in items), items)
        self.assertTrue(any("-$250.00" in i and "Form 8825" in i and "Rental Partners LP" in i for i in items))

    def test_ptp_with_code_zz_is_a_review_check(self):
        items = build(self.routed({"11": {"ZZ": "0"}}))["open_items"]
        self.assertTrue(any("code ZZ ($0.00) includes the $400.00" in i for i in items), items)


class K2PartsIXIXII(unittest.TestCase):
    """Schedule K-2/K-3 (Form 1065) Part I boxes and Parts XI and XII in the return."""

    def test_parts(self):
        half = {"numerator": 1, "denominator": 2}
        ok = {"attached": True, "reviewed": True}
        q = return_input()
        q["k2"] = {"shares": {"A": half, "B": half},
                   "part1": {"k2": {"10": ok}, "k3": {"A": {"10": ok}}},
                   "part11": {"covered": True, "units_outstanding": 100, "units_held": {"A": 60, "B": 40},
                              "periods": [{"dividends": "0.1250", "dividend_equivalents": "0.0075"}], "reviewed": True},
                   "part12": {"lines": {"5a": {"gross": "1000.00", "rate": "0.30"},
                                        "5b": {"gross": "10.00", "rate": "0.15"}}, "reviewed": True}}
        k = build(q)["forms"]["k2_k3"]
        self.assertEqual(k["part1"]["k2"][0]["box"], "10")
        self.assertTrue(k["part1"]["k3"]["A"][0]["partner_share"])
        self.assertEqual(k["part11"]["k3"]["A"]["2"], 60)
        self.assertEqual(str(k["part12"]["6"]), "301.50")
        q["k2"]["part11"]["units_held"] = {"A": 60, "C": 40}
        with self.assertRaises(WorkpaperError):
            build(q)


class K2PlainErrors(unittest.TestCase):
    def test_a_plain_part_error_gets_a_fix(self):
        half = {"numerator": 1, "denominator": 2}
        q = return_input()
        part4 = part4_inputs()
        part4.pop("shares")
        part4["partner_kinds"] = {"A": "domestic_corporation", "B": "individual"}
        part4["partner_qbai_specific"] = {"A": "0.00"}
        part4["section1"] = dict(part4["section1"], **{"8": "1000.005"})   # the Part IV module raises a plain error
        q["k2"] = {"shares": {"A": half, "B": half}, "part4": part4}
        with self.assertRaisesRegex(WorkpaperError, "Schedule K-2/K-3"):
            build(q)


class Year2024Refuses2025Inputs(unittest.TestCase):
    def test_2024_domestic_filing_exception(self):
        q = return_input()
        q["k2k3_exception"] = dict(k2k3(), tax_year=2024, form1065_filing_date="2025-03-14")
        for p in q["k2k3_exception"]["partners"]:
            p["k1_furnished_date"] = p["notified_date"] = "2025-03-10"
        out = build(q, tax_year=2024)
        self.assertFalse(any("K-2" in i and "exception" in i.lower() for i in out["open_items"]))
        with self.assertRaisesRegex(WorkpaperError, "tax year must be the return's"):
            build(dict(q, k2k3_exception=k2k3()), tax_year=2024)

    def test_2024_schedules_k2_k3(self):
        # f1065sk2--2024.pdf: Part IV line 3 and Part X Section 1 lines 15, 16 and 19 are reserved.
        q = return_input()
        half = {"numerator": 1, "denominator": 2}
        part4 = part4_inputs()
        part4.pop("shares")
        part4["partner_kinds"] = {"A": "domestic_corporation", "B": "individual"}
        part4["partner_qbai_specific"] = {"A": "0.00"}
        part4["section1"] = dict(part4["section1"], **{"3a": "0.00", "3b": "0.00"})
        q["k2"] = {"shares": {"A": half, "B": half}, "part4": part4}
        out = build(q, tax_year=2024)
        self.assertEqual(out["forms"]["k2_k3"]["part4"]["k3"]["A"]["8"], Decimal("500.00"))
        self.assertTrue(any("2024 Schedules K-2 and K-3" in n for n in out["review_notes"] + out["open_items"]))
        part4["section1"]["3a"] = "10.00"
        with self.assertRaisesRegex(WorkpaperError, "line 3 is reserved"):
            build(q, tax_year=2024)
        part4["section1"]["3a"] = "0.00"
        q["k2"]["part10"] = {"items": [{"section": "1", "line": "15", "description": "Other gain", "a": "800.00",
                                        "b": "0.00", "c": "800.00", "d": "0.00", "e": "0.00", "f": "0.00",
                                        "g": "0.00"}],
                             "recipients": {"B": {"rental_ecie_election": False}}}
        with self.assertRaisesRegex(WorkpaperError, "line 15 is reserved"):
            build(q, tax_year=2024)
        q["k2"]["part10"]["items"][0]["line"] = "20"
        self.assertIn("part10", build(q, tax_year=2024)["forms"]["k2_k3"])

    def test_2025_pinned_inputs_are_refused_for_2024(self):
        q = return_input()
        q["header_print"] = {}
        with self.assertRaisesRegex(WorkpaperError, "2025-pinned inputs: header_print"):
            build(q, tax_year=2024)
