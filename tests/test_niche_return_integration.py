"""Whole-return links for niche calculations (synthetic)."""
import copy
import unittest

from taxora.form1120_return import build as build_1120
from taxora.form4626 import corporate_amt
from taxora.niche_return_integration import (
    form1120_with_1118,
    form1120_with_camt,
    form8804_with_8805_statements,
)


def small_1120():
    page1 = dict(gross_receipts="500000", returns_allowances="0", cost_of_goods_sold="200000",
                 payments="15000", nol_deduction="0", special_deductions="0",
                 dividends="0", interest="0", other_income="0", salaries="150000", taxes_licenses="0",
                 depreciation="0", advertising="0", other_deductions="50000")
    return {"header": {"name": "Synthetic Widgets, Inc.", "ein": "00-0000099"}, "page1": page1,
            "estimated_tax_penalty": "250",
            "schedule_l": {"beginning": {"1": "50000", "22b": "10000", "25": "40000"},
                           "ending": {"1": "115250", "18": "6250", "22b": "10000", "25": "99000"}},
            "schedule_m1": dict(net_income_per_books="79000", federal_income_tax_per_books="21000",
                                excess_capital_losses="0", income_not_recorded_on_books="0",
                                expenses_not_deducted="0", income_on_books_not_on_return="0",
                                deductions_not_charged_to_books="0"),
            "schedule_m2": dict(beginning="40000", net_income_per_books="79000", other_increases="0",
                                cash_distributions="20000", stock_distributions="0",
                                property_distributions="0", other_decreases="0")}


class WholeReturnIntegrationTests(unittest.TestCase):
    def test_form4626_camt_flows_to_form1120_schedule_j_line3(self):
        part_ii = {"afs": {"1a": "1000000"}, "regular_tax": "0"}
        camt = corporate_amt(determined_previously=True, fpmg=False, part_ii=part_ii, reviewed=True)
        q = form1120_with_camt(small_1120(), camt)
        self.assertEqual(q["page1"]["schedule_j_inputs"]["camt"], f"{camt['part_ii']['13']:.2f}")
        out = build_1120(q)
        self.assertEqual(out["schedule_j"]["3"], camt["part_ii"]["13"])

    def test_form4626_conflicting_hand_entered_camt_is_refused(self):
        camt = corporate_amt(determined_previously=True, fpmg=False,
                             part_ii={"afs": {"1a": "1000000"}, "regular_tax": "0"}, reviewed=True)
        q = small_1120()
        q["page1"]["schedule_j_inputs"] = {"camt": "1.00"}
        with self.assertRaises(ValueError):
            form1120_with_camt(q, camt)

    def test_form1118_input_set_is_placed_without_conflicting_credit_line(self):
        q = small_1120()
        q["page1"]["schedule_j_inputs"] = {"credit_lines": {"5a": "1.00"}}
        with self.assertRaises(ValueError):
            form1120_with_1118(q, {"us_tax_liability": "1.00"})
        q2 = form1120_with_1118(small_1120(), {"us_tax_liability": "1.00"})
        self.assertEqual(q2["page1"]["schedule_j_inputs"]["form_1118"], {"us_tax_liability": "1.00"})
        self.assertEqual(small_1120()["page1"].get("schedule_j_inputs"), None)

    def test_form8804_and_statements_share_one_engine(self):
        zero = {"ordinary": "0", "gain_28_rate": "0", "unrecaptured_1250": "0",
                "adjusted_net_capital_gain": "0"}
        def partner(pid, corporate, **ecti):
            return {"partner_id": pid, "corporate": corporate, "ecti": dict(zero, **ecti),
                    "state_local_reduction": dict(zero), "certified_reduction": dict(zero)}
        q = {"tax_year": 2025, "publicly_traded_partnership": False,
             "partners": [partner("CORP", True, ordinary="10000.00")],
             "payments": {k: "0" for k in ("6a", "6b", "6c", "6d", "6e", "6f", "6g")},
             "schedule_a_penalty": "0", "allocated_to_partners": "0",
             "source_id": "src-8804", "reviewed": True}
        partnership = {"name": "Synthetic Partnership", "ein": "00-0000001", "address": "1 Main St",
                       "withholding_agent_name": "SAME", "withholding_agent_ein": None,
                       "owns_partnership_interests": False}
        partners = [{"partner_id": "CORP", "name": "Synthetic Corp", "us_identifying_number": "00-0000002",
                     "address": "1 Main St", "account_number": None, "partner_type": "corporation",
                     "country_code": "CA", "ecti_exempt_in_part": False, "beneficiaries": None}]
        bundle = form8804_with_8805_statements(q, partnership, partners)
        self.assertEqual(bundle["form_8804"]["lines"]["5f"], "2100.00")
        self.assertEqual(len(bundle["forms_8805"]["forms"]), 1)
        self.assertEqual(bundle["forms_8805"]["forms"][0]["lines"]["10"], "2100.00")


if __name__ == "__main__":
    unittest.main()
