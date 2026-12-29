"""Focused tests for the corporate/individual niche Calculate adapters."""
from decimal import Decimal
import unittest

from taxora import form_screens
from taxora import niche_calcs_corp as n
from taxora.print_from_calc import entry_values

from test_form1118 import request as request_1118
from test_form8082_aar import request as request_8082
from test_form8978 import request as request_8978
from test_loss_limitations import fixture as loss_fixture
from test_individual_nol import fixture as nol_fixture


ADAPTERS = (
    ("1120c", n.form1120c),
    ("1120l", n.form1120l),
    ("1120pc", n.form1120pc),
    ("1120rei", n.form1120reit),
    ("1120ric", n.form1120ric),
    ("4626", n.form4626),
    ("3468", n.form3468),
    ("4136", n.form4136),
    ("1118", n.form1118),
    ("4970", n.form4970),
    ("4972", n.form4972),
    ("6198", n.form6198),
    ("172", n.form172),
    ("8082", n.form8082),
    ("8282", n.form8282),
    ("8892", n.form8892),
    ("8978", n.form8978),
)


def fuel_data():
    return {"reviewed": True, "activities": [dict(
        code="561730", make="Alpha", model="A1", equipment="Mower",
        gas_gallons="100", gas_cost="312.50", diesel_gallons="0", diesel_cost="0")]}


class AdapterTests(unittest.TestCase):
    def test_proposed_entry_lines_are_on_the_screens(self):
        for form, lines in n.FORM_ENTRIES.items():
            names = {field.line for section in form_screens.sections_for(form)
                     for field in section.fields}
            self.assertEqual(set(lines) - names, set(), form)

    def test_blank_entries_refuse_for_every_adapter(self):
        for form, adapter in ADAPTERS:
            with self.subTest(form=form), self.assertRaises(ValueError):
                adapter({}, {})

    def test_corporate_returns_calculate_and_map(self):
        c = n.form1120c({"1c": "100000", "12": "40000"}, {"total_assets": "50000"})
        self.assertEqual(c["page1"]["27"], Decimal("60000.00"))
        self.assertEqual(c["page1"]["28"], Decimal("12600.00"))
        self.assertTrue(entry_values("1120c", c, page=1)[0])

        l = n.form1120l({"1": "1000000"}, {
            "reserves": {"beginning": {"1": "700000"}, "end": {"1": "1000000"}},
            "tax_exempt_interest": "10000", "dividends": {"1": "100000"},
            "nol_post_2017": "999999"})
        self.assertEqual(l["page1"]["25"], Decimal("153600.00"))
        self.assertTrue(entry_values("1120l", l, page=1)[0])

        pc = n.form1120pc({}, {"premiums": {"1": "1000000"}, "losses": {}})
        self.assertEqual(pc["page1"]["1"], Decimal("1000000.00"))
        self.assertEqual(pc["page1"]["3a"], Decimal("210000.00"))
        self.assertTrue(entry_values("1120pc", pc, page=1)[0])

        reit = n.form1120reit({"3": "1000000"}, {
            "source_of_income": {"1a": "1000000", "3": "1000000", "6": "1000000"},
            "deductions": {"16": "400000"}, "dividends": {"1": "450000", "2": "50000"},
            "nol_post_2017": "900000", "payments": {"25b": "5000"}})
        self.assertEqual(reit["part_i"]["23"], Decimal("20000"))
        self.assertTrue(entry_values("1120rei", reit, page=1)[0])

        ric = n.form1120ric({"1": "100000"}, {
            "deductions": {"19": "10000"}, "ordinary_dividends": {"1": "80000", "6": "5000"},
            "capital_gain_dividends": {"2": "20000"}, "net_capital_gain": "30000",
            "tax": {"1c": "200"}, "payments": {"28b": "4000", "28c": "500"}})
        self.assertEqual(ric["part_i"]["31"], Decimal("0.00"))
        self.assertTrue(entry_values("1120ric", ric, page=1)[0])

    def test_4626_and_3468(self):
        amt = n.form4626({}, {"determined_previously": True, "fpmg": False, "part_ii": {
            "afs": {"1a": "2000000", "2n": "-500000"}, "regular_tax": "25000"}})
        self.assertEqual(amt["part_ii"]["13"], Decimal("200000.00"))
        self.assertTrue(entry_values("4626", amt, page=1)[0])

        credit = n.form3468({}, {"part_ii": {"1a": "1000", "5a": "500", "6": "3"}})
        self.assertEqual(credit["sections"]["part_ii"]["lines"]["7"], Decimal("303"))
        self.assertTrue(entry_values("3468", credit, page=2)[0])

    def test_4136_1118_and_workpaper_forms(self):
        fuel = n.form4136({}, {"request": fuel_data()})
        self.assertEqual(fuel["main"]["total"], Decimal("18.30"))

        foreign = n.form1118({}, {"request": request_1118()})
        self.assertEqual(foreign["part_iii_line10"], Decimal("6300.00"))

        f4970 = n.form4970({"1": "12000", "2": "0", "4": "300", "6": "600"}, {
            "throwback_distributions": ["4000", "4000", "4000"],
            "taxable_income_by_year": {"2020": "10000", "2021": "20000", "2022": "30000",
                                       "2023": "40000", "2024": "50000"},
            "reviewed_tax_by_year": {
                "2021": {"tax_with_distribution": "5000", "tax_without_distribution": "3000",
                         "credit_adjustment": "100", "amt_adjustment": "0", "reviewed": True},
                "2022": {"tax_with_distribution": "7000", "tax_without_distribution": "5000",
                         "credit_adjustment": "0", "amt_adjustment": "50", "reviewed": True},
                "2023": {"tax_with_distribution": "9000", "tax_without_distribution": "7000",
                         "credit_adjustment": "0", "amt_adjustment": "0", "reviewed": True}}})
        self.assertEqual(f4970["lines"]["28"], Decimal("5649.99"))
        self.assertTrue(entry_values("4970", f4970, page=1)[0])

        f4972 = n.form4972({"8": "30000", "6": "1000"}, {
            "entire_balance": True, "rolled_over": False, "born_before_1936_qualifies": True,
            "used_before": False, "use_10_year": True})
        self.assertEqual(f4972["lines"]["30"], Decimal("2721.00"))
        self.assertNotIn("20", f4972["lines"])  # four-decimal ratio line stays manual
        self.assertTrue(entry_values("4972", f4972, page=1)[0])

        not_at_risk = n.form6198({}, {"workpaper": loss_fixture(), "activity_id": "A"})
        self.assertEqual(not_at_risk["lines"]["5"], "-28000.00")
        self.assertTrue(entry_values("6198", not_at_risk, page=1)[0])

        estate_nol = n.form172({"1": "-20000", "2": "5000", "3": "1000"}, {})
        self.assertEqual(estate_nol["lines"]["24"], Decimal("-16000.00"))
        self.assertEqual(estate_nol["nol"], Decimal("16000.00"))
        self.assertTrue(entry_values("172", estate_nol, page=1)[0])

        individual_nol = n.form172({}, {"mode": "individual_workpaper",
                                       "workpaper": nol_fixture()})
        self.assertTrue(individual_nol["lines"])
        self.assertTrue(entry_values("172", individual_nol, page=1)[0])

    def test_8082_8282_8892_and_8978(self):
        aar = n.form8082({}, {"request": request_8082()})
        self.assertEqual(aar["form_1065_line_26"], "415.00")

        donee = n.form8282({}, {
            "original_received": "2022-03-01", "disposed": "2025-03-01",
            "charitable_deduction_property": True, "value_stated_500_or_less": False,
            "consumed_for_exempt_purpose": False})
        self.assertTrue(donee["required"])
        self.assertEqual(donee["due"].isoformat(), "2025-07-04")

        payment = n.form8892({}, {"gift_tax_709": "10", "gst_709": "5"})
        self.assertEqual(payment["total_payment"], Decimal("15.00"))

        partner = n.form8978({}, {"request": request_8978()})
        self.assertEqual(partner["14"], "0.00")
        self.assertTrue(entry_values("8978", partner, page=1)[0])

    def test_answer_shape_and_unknown_keys_refuse(self):
        for form, adapter in (("1120pc", n.form1120pc), ("8282", n.form8282),
                              ("8892", n.form8892), ("4626", n.form4626),
                              ("3468", n.form3468)):
            with self.subTest(form=form), self.assertRaises(ValueError):
                adapter({}, {"not_a_real_answer": "1"})
        with self.assertRaises(ValueError):
            n.form1118({}, {"request": "{not json"})
        with self.assertRaises(ValueError):
            n.form6198({}, {"workpaper": loss_fixture()})  # more than one 6198 activity


if __name__ == "__main__":
    unittest.main()
