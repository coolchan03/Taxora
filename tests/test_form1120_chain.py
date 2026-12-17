"""Form 1120 page 1 income, deductions and tax chain. Synthetic amounts only.

Printed lines: 1c = 1a - 1b; 3 = 1c - 2; 11 = 3 through 10 (4 dividends, 5 interest, 10 other);
27 = 12 through 26 (13 salaries, 17 taxes, 20 depreciation, 22 advertising, 26 other);
28 = 11 - 27; 29c = 29a + 29b; 30 = 28 - 29c; 31 = Schedule J line 12; 35 owed; 36 overpayment.
"""
import unittest
from decimal import Decimal

from taxora.form1120_chain import compute


BASE = dict(
    gross_receipts="1000000.00", returns_allowances="10000.00", cost_of_goods_sold="400000.00",
    dividends="5000.00", interest="2000.00", other_income="1000.00",
    salaries="200000.00", taxes_licenses="0.00", depreciation="0.00", advertising="0.00",
    other_deductions="0.00", nol_deduction="0.00", special_deductions="0.00",
    payments="0.00",
)


class Form1120ChainTests(unittest.TestCase):
    def test_form8993_section250_deduction_flows_through_schedule_c_and_form1120(self):
        from tests.test_form1120_schedule_c import workpaper
        from tests.test_form8993 import workpaper as section250_workpaper
        dividends = workpaper()
        dividends["dividends"] = []
        section250 = section250_workpaper()
        section250["exclusions"] = {key: "0.00" for key in section250["exclusions"]}
        section250["dei_allocable_deductions"] = "0.00"
        section250["qbai"] = "0.00"
        section250["foreign_receipts"] = {"general": "100000.00", "intangible": "0.00", "services": "0.00"}
        section250["foreign_cogs"] = {"general": "0.00", "intangible": "0.00", "services": "0.00"}
        section250["foreign_allocable_deductions"] = {"general": "0.00", "intangible": "0.00", "services": "0.00"}
        section250["interest_deductions"] = section250["research_deductions"] = "0.00"
        section250["other_apportioned_deductions"] = "0.00"
        section250["gilti_inclusion"] = section250["section78_gilti_grossup"] = "0.00"
        result = compute(**{**BASE, "dividends": "0.00", "special_deductions": "37500.00",
                           "schedule_c_inputs": dividends,
                           "form8993_inputs": {"workpaper": section250,
                                                "taxable_income_without_section250": "393000.00"}})
        self.assertEqual(result["form_8993"]["section250_deduction"], Decimal("37500.00"))
        self.assertEqual(result["schedule_c"]["line22"], Decimal("37500.00"))
        self.assertEqual(result["schedule_c"]["line24"], Decimal("37500.00"))
        self.assertEqual(result["29b"], Decimal("37500.00"))
        self.assertEqual(result["30"], Decimal("355500.00"))
        self.assertEqual(result["30"] + result["schedule_c"]["line22"],
                         result["form_8993"]["lines"][24])

    def test_schedule_c_computes_page1_dividends_and_special_deduction(self):
        from tests.test_form1120_schedule_c import workpaper
        result = compute(**{**BASE, "dividends": "200000.00", "special_deductions": "115000.00",
                           "schedule_c_inputs": workpaper()})
        self.assertEqual(result["4"], Decimal("200000.00"))
        self.assertEqual(result["29b"], Decimal("115000.00"))
        self.assertEqual(result["schedule_c"]["line23"], Decimal("200000.00"))
        self.assertEqual(result["schedule_c"]["line24"], Decimal("115000.00"))

    def test_schedule_c_must_reconcile_dividends_and_special_deduction(self):
        from tests.test_form1120_schedule_c import workpaper
        with self.assertRaisesRegex(ValueError, "line 29b"):
            compute(**{**BASE, "dividends": "200000.00", "special_deductions": "115001.00",
                       "schedule_c_inputs": workpaper()})

    def test_gross_profit_and_total_income(self):
        r = compute(**BASE)
        self.assertEqual(r["1c"], Decimal("990000.00"))
        self.assertEqual(r["3"], Decimal("590000.00"))
        self.assertEqual(r["11"], Decimal("598000.00"))

    def test_taxable_income_and_flat_tax(self):
        r = compute(**BASE)
        self.assertEqual(r["27"], Decimal("200000.00"))
        self.assertEqual(r["28"], Decimal("398000.00"))
        self.assertEqual(r["30"], Decimal("398000.00"))
        self.assertEqual(r["31"], Decimal("83580.00"))  # 21% of 398000.00
        self.assertEqual(r["31"], r["schedule_j"]["12"])

    def test_schedule_j_reviewed_credits_flow_into_form1120_tax_and_balance(self):
        r = compute(**{**BASE, "payments": "80000.00",
                       "schedule_j_inputs": {"credit_lines": {"5a": "1000.00"}}})
        self.assertEqual(r["schedule_j"]["1a"], Decimal("83580.00"))
        self.assertEqual(r["schedule_j"]["6"], Decimal("1000.00"))
        self.assertEqual(r["31"], Decimal("82580.00"))
        self.assertEqual(r["35"], Decimal("2580.00"))

    def test_schedule_j_other_taxes_flow_into_form1120_tax_and_balance(self):
        r = compute(**{**BASE, "schedule_j_inputs": {"other_tax_lines": {"9b": "300.00"}}})
        self.assertEqual(r["schedule_j"]["10"], Decimal("300.00"))
        self.assertEqual(r["31"], Decimal("83880.00"))

    def test_schedule_j_limit_refusal_propagates_to_form1120(self):
        with self.assertRaisesRegex(ValueError, "credits exceed"):
            compute(**{**BASE, "schedule_j_inputs": {"credit_lines": {"5a": "90000.00"}}})

    def test_schedule_j_payment_lines_sum_to_form1120_line33_and_reconcile(self):
        payment_lines = {key: "0.00" for key in
                         ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        payment_lines.update({"13": "100.00", "14": "500.00", "17": "200.00",
                              "20a": "25.00", "22a": "75.00"})
        result = compute(**{**BASE, "payments": "900.00",
                            "schedule_j_inputs": {"payment_lines": payment_lines}})
        self.assertEqual(result["schedule_j"]["19"], Decimal("800.00"))
        self.assertEqual(result["schedule_j"]["21"], Decimal("25.00"))
        self.assertEqual(result["schedule_j"]["23"], Decimal("900.00"))
        self.assertEqual(result["36"], Decimal("0.00"))

    def test_schedule_j_payment_total_must_match_form1120_line33(self):
        payment_lines = {key: "0.00" for key in
                         ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        payment_lines["14"] = "1.00"
        with self.assertRaisesRegex(ValueError, "line 33 payments do not reconcile"):
            compute(**{**BASE, "payments": "0.00",
                       "schedule_j_inputs": {"payment_lines": payment_lines}})

    def test_schedule_j_reserved_line16_must_be_zero(self):
        payment_lines = {key: "0.00" for key in
                         ("13", "14", "15", "16", "17", "18", "20a", "20b", "20c", "20z", "22a", "22b")}
        payment_lines["16"] = "1.00"
        with self.assertRaisesRegex(ValueError, "line 16 is reserved"):
            compute(**{**BASE, "payments": "1.00",
                       "schedule_j_inputs": {"payment_lines": payment_lines}})

    def test_tax_is_quantized_to_cents_half_up(self):
        r = compute(**{**BASE, "salaries": "200000.01"})
        # taxable 397999.99 * 0.21 = 83579.9979 -> 83580.00
        self.assertEqual(r["31"], Decimal("83580.00"))

    def test_amount_owed_when_payments_short(self):
        r = compute(**{**BASE, "payments": "80000.00"})
        self.assertEqual(r["35"], Decimal("3580.00"))
        self.assertEqual(r["36"], Decimal("0.00"))

    def test_overpayment_when_payments_exceed_tax(self):
        r = compute(**{**BASE, "payments": "90000.00"})
        self.assertEqual(r["36"], Decimal("6420.00"))
        self.assertEqual(r["35"], Decimal("0.00"))

    def test_nol_and_special_deductions_reduce_taxable_income(self):
        r = compute(**{**BASE, "nol_deduction": "10000.00", "special_deductions": "2000.00"})
        self.assertEqual(r["29c"], Decimal("12000.00"))
        self.assertEqual(r["30"], Decimal("386000.00"))

    def test_loss_gives_zero_tax_not_negative(self):
        r = compute(**{**BASE, "gross_receipts": "1000.00", "returns_allowances": "0.00",
                       "salaries": "500000.00"})
        self.assertLess(r["30"], 0)
        self.assertEqual(r["31"], Decimal("0.00"))

    def test_blank_input_refused(self):
        with self.assertRaises(ValueError):
            compute(**{**BASE, "gross_receipts": None})


if __name__ == "__main__":
    unittest.main()


class Form1120NolLimitAndScheduleJTests(unittest.TestCase):
    def test_nol_at_80_percent_limit_allowed(self):
        # Line 28 = 398,000; base = 398,000 - special 0; 80% = 318,400.
        r = compute(**dict(BASE, nol_deduction="318400.00"))
        self.assertEqual(r["30"], Decimal("79600.00"))

    def test_nol_above_80_percent_refused(self):
        with self.assertRaises(ValueError):
            compute(**dict(BASE, nol_deduction="318400.01"))

    def test_special_deductions_reduce_nol_base(self):
        # Section 250 is a special deduction on line 29b and is excluded from the 80% limit base.
        r = compute(**dict(BASE, special_deductions="10000.00", nol_deduction="320400.00",
                           pre2018_nol_carryover="10000.00", post2017_nol_carryover="310400.00"))
        self.assertEqual(r["29a"], Decimal("320400.00"))
        self.assertEqual(r["30"], Decimal("67600.00"))

    def test_pre2018_nol_is_used_before_post2017_eighty_percent_limit(self):
        r = compute(**dict(BASE, pre2018_nol_carryover="10000.00",
                           post2017_nol_carryover="500000.00", nol_deduction="320400.00"))
        self.assertEqual(r["29a"], Decimal("320400.00"))
        self.assertEqual(r["30"], Decimal("77600.00"))

    def test_split_nol_must_match_reported_line29a_amount(self):
        with self.assertRaisesRegex(ValueError, "does not match the reviewed vintage computation"):
            compute(**dict(BASE, pre2018_nol_carryover="10000.00",
                           post2017_nol_carryover="500000.00", nol_deduction="320399.99"))


class ScheduleJTests(unittest.TestCase):
    def test_income_tax_is_21_percent_of_page1_line30(self):
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="100000.00")
        self.assertEqual(r["1a"], Decimal("21000.00"))
        self.assertEqual(r["2"], Decimal("21000.00"))
        self.assertEqual(r["7"], Decimal("21000.00"))
        self.assertEqual(r["11a"], Decimal("21000.00"))
        self.assertEqual(r["12"], Decimal("21000.00"))

    def test_schedule_j_line12_ties_to_page1_line31(self):
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="398000.00")
        self.assertEqual(r["12"], compute(**BASE)["31"])

    def test_negative_taxable_income_gives_zero(self):
        from taxora.form1120_chain import schedule_j
        self.assertEqual(schedule_j(taxable_income="-5.00")["12"], Decimal("0.00"))

    def test_credits_refused_until_built(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", credits="100.00")


class ScheduleJCreditsAndOtherTaxesTests(unittest.TestCase):
    def test_computed_form8611_recapture_flows_to_schedule_j_line9b(self):
        from tests.test_hoa_form8611 import workpaper
        wp = workpaper(unused_credits="0", unused_basis_addition_credits="0", interest="0")
        result = compute(**{**BASE, "schedule_j_inputs": {"form_8611": [wp]}})
        self.assertEqual(result["schedule_j"]["9b"], Decimal("79.82"))
        self.assertEqual(result["schedule_j"]["10"], Decimal("79.82"))
        self.assertEqual(result["31"], Decimal("83659.82"))
        self.assertEqual(result["form_8611"][0]["lines"][14], Decimal("79.82"))

    def test_computed_form8611_cannot_be_duplicated_on_schedule_j_line9b(self):
        from tests.test_hoa_form8611 import workpaper
        with self.assertRaisesRegex(ValueError, "Do not duplicate"):
            compute(**{**BASE, "schedule_j_inputs": {
                "form_8611": [workpaper(unused_credits="0", unused_basis_addition_credits="0",
                                         interest="0")],
                "other_tax_lines": {"9b": "79.82"}}})

    def test_credits_reduce_line7_and_flow_to_line12(self):
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="100000.00", credit_lines={"5c": "1000.00", "5a": "500.00"})
        self.assertEqual(r["4"], Decimal("21000.00"))
        self.assertEqual(r["6"], Decimal("1500.00"))
        self.assertEqual(r["7"], Decimal("19500.00"))
        self.assertEqual(r["12"], Decimal("19500.00"))

    def test_credit_over_tax_refused(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", credit_lines={"5c": "22000.00"})

    def test_unknown_credit_line_refused(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", credit_lines={"5g": "1.00"})

    def test_phc_and_other_taxes_add_to_line11a(self):
        from taxora.form1120_chain import schedule_j
        r = schedule_j(taxable_income="100000.00", phc_tax="200.00",
                       other_tax_lines={"9b": "300.00", "9z": "50.00"})
        self.assertEqual(r["10"], Decimal("350.00"))
        self.assertEqual(r["11a"], Decimal("21000.00") + Decimal("200.00") + Decimal("350.00"))

    def test_deferred_taxes_refused_when_nonzero(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", deferred_11b="5.00")

    def test_blank_other_tax_line_refused_not_zeroed(self):
        from taxora.form1120_chain import schedule_j
        with self.assertRaises(ValueError):
            schedule_j(taxable_income="100000.00", other_tax_lines={"9b": None})
