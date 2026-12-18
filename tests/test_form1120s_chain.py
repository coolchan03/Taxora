"""Tests for Form 1120-S (2025) page 1 income, deductions, ordinary income and tax/payment lines.

Synthetic amounts only. Printed captions verified against the 2025 Form 1120-S page 1
(f1120s--2025.pdf, Federal_Tax_Library 02_Forms/2025_Entities).
"""
import unittest
from decimal import Decimal

from taxora.form1120s_chain import compute


INCOME = dict(
    gross_receipts="500000.00", returns_allowances="5000.00", cost_of_goods_sold="200000.00",
    gain_form_4797="3000.00", other_income="1500.00",
)
DEDUCTIONS = dict(
    compensation_officers="60000.00", salaries="80000.00", repairs="1000.00", bad_debts="0.00",
    rents="6000.00", taxes_licenses="4000.00", interest="2000.00", depreciation="5000.00",
    depletion="0.00", advertising="1500.00", pension="2500.00", employee_benefits="3000.00",
    energy_efficient_buildings="0.00", other_deductions="2000.00",
)
TAX_AND_PAYMENTS = dict(
    excess_net_passive_income_tax="0.00", schedule_d_tax="0.00",
    lifo_recapture_tax="0.00", other_line23c_taxes="0.00",
    estimated_payments="10000.00", tax_deposited_7004="0.00", fuel_credit="0.00",
    elective_payment_3800="0.00", estimated_penalty="0.00",
)
BASE = {**INCOME, **DEDUCTIONS, **TAX_AND_PAYMENTS}
BASE["form4797_inputs"] = {"part1": [], "line10": "3000.00"}
BASE["other_income_inputs"] = {"items": [{"description": "Synthetic other business income",
    "income_type": "other", "source_reference": "synthetic-ledger:OTHER-01", "amount": "1500.00",
    "trade_or_business": True, "included_lines_1_to_4": False}]}
BASE["other_deductions_inputs"] = {"items": [{"description": "Synthetic professional fees",
    "deduction_type": "professional_fees", "source_reference": "synthetic-ledger:LEGAL-01",
    "amount": "2000.00", "allowable_trade_or_business": True, "reported_elsewhere": False}]}
BASE["excess_net_passive_inputs"] = {
    "accumulated_e_and_p_at_year_end": False,
    "gross_receipts": "1000000.00", "passive_investment_income": "0.00",
    "directly_connected_deductions": "0.00", "taxable_income": "0.00",
}


class Form1120SIncomeTests(unittest.TestCase):
    def test_nonzero_line5_requires_itemized_statement(self):
        inputs = dict(BASE)
        del inputs["other_income_inputs"]
        with self.assertRaisesRegex(ValueError, "line 5 requires a reviewed type-and-amount statement"):
            compute(**inputs)

    def test_line5_statement_amount_must_reconcile(self):
        inputs = dict(BASE, other_income_inputs={"items": [{"description": "Synthetic other business income",
            "income_type": "other", "source_reference": "synthetic-ledger:OTHER-01", "amount": "1499.99",
            "trade_or_business": True, "included_lines_1_to_4": False}]})
        with self.assertRaisesRegex(ValueError, "line 5 does not reconcile"):
            compute(**inputs)

    def test_nonzero_line4_requires_form4797_workpaper(self):
        inputs = dict(BASE)
        del inputs["form4797_inputs"]
        with self.assertRaisesRegex(ValueError, "line 4 requires Form 4797"):
            compute(**inputs)

    def test_line4_reconciles_to_form4797_line17(self):
        inputs = dict(BASE, form4797_inputs={"part1": [], "line10": "2999.99"})
        with self.assertRaisesRegex(ValueError, "line 4 does not reconcile"):
            compute(**inputs)

    def test_section_1231_gain_stays_off_line_4(self):
        # f4797 (2025) line 7: S corporations report line 7 on Schedule K line 9 and skip
        # lines 8, 9, 11 and 12, so a Part I gain does not reach page 1 line 4.
        inputs = dict(BASE, form4797_inputs={"part1": [{"proceeds": "5000", "cost": "1000"}],
                                             "line10": "3000.00"})
        self.assertEqual(compute(**inputs)["6"], Decimal("299500.00"))  # same as BASE

    def test_line_1c_is_gross_receipts_less_returns(self):
        self.assertEqual(compute(**BASE)["1c"], Decimal("495000.00"))

    def test_line_3_gross_profit_subtracts_cogs(self):
        self.assertEqual(compute(**BASE)["3"], Decimal("295000.00"))

    def test_line_6_total_income_adds_3_through_5(self):
        # 295000.00 + 3000.00 (4797) + 1500.00 (other) = 299500.00
        self.assertEqual(compute(**BASE)["6"], Decimal("299500.00"))

    def test_total_income_may_be_a_loss(self):
        r = compute(**{**BASE, "gross_receipts": "1000.00", "returns_allowances": "0.00",
                       "cost_of_goods_sold": "5000.00", "gain_form_4797": "0.00",
                       "form4797_inputs": {"part1": [], "line10": "0.00"},
                       "other_income": "0.00", "other_income_inputs": {"items": []}})
        self.assertEqual(r["6"], Decimal("-4000.00"))


class Form1120SDeductionTests(unittest.TestCase):
    def test_nonzero_line20_requires_itemized_statement(self):
        inputs = dict(BASE)
        del inputs["other_deductions_inputs"]
        with self.assertRaisesRegex(ValueError, "line 20 requires an itemized deduction statement"):
            compute(**inputs)

    def test_line20_statement_amount_must_reconcile(self):
        inputs = dict(BASE, other_deductions_inputs={"items": [{"description": "Synthetic professional fees",
            "deduction_type": "professional_fees", "source_reference": "synthetic-ledger:LEGAL-01",
            "amount": "1999.99", "allowable_trade_or_business": True, "reported_elsewhere": False}]})
        with self.assertRaisesRegex(ValueError, "line 20 does not reconcile"):
            compute(**inputs)

    def test_line_21_total_deductions_include_line_7_through_20(self):
        # 60000 + 80000 + 1000 + 0 + 6000 + 4000 + 2000 + 5000 + 0 + 1500 + 2500 + 3000 + 0 + 2000
        self.assertEqual(compute(**BASE)["21"], Decimal("167000.00"))

    def test_line_19_energy_efficient_buildings_is_in_total(self):
        r = compute(**{**BASE, "energy_efficient_buildings": "700.00"})
        self.assertEqual(r["21"], Decimal("167700.00"))

    def test_line_22_ordinary_business_income(self):
        # 299500.00 - 167000.00
        self.assertEqual(compute(**BASE)["22"], Decimal("132500.00"))

    def test_ordinary_business_loss_is_negative(self):
        r = compute(**{**BASE, "salaries": "400000.00"})
        # line 21 becomes 167000.00 + 320000.00 = 487000.00; 299500.00 - 487000.00
        self.assertEqual(r["22"], Decimal("-187500.00"))


class Form1120STaxAndPaymentTests(unittest.TestCase):
    def test_missing_passive_income_worksheet_is_not_assumed_zero(self):
        inputs = dict(BASE)
        del inputs["excess_net_passive_inputs"]
        with self.assertRaises(TypeError):
            compute(**inputs)

    def test_refuses_built_in_gains_tax_from_schedule_d(self):
        with self.assertRaisesRegex(ValueError, "Schedule D"):
            compute(**{**BASE, "schedule_d_tax": "100.00"})

    def test_schedule_d_workpaper_computes_line23b_and_page1_settlement(self):
        result = compute(**{**BASE,
            "schedule_d_builtin_gains_inputs": {
                "line16": "100000.00", "line17": "80000.00", "schedule_b_line8": "90000.00",
                "line19": "0.00", "line22": "0.00"},
            "estimated_payments": "10000.00"})
        self.assertEqual(result["23b"], Decimal("16800.00"))
        self.assertEqual(result["23c"], Decimal("16800.00"))
        self.assertEqual(result["26"], Decimal("6800.00"))
        self.assertEqual(result["27"], Decimal("0.00"))

    def test_naked_nonzero_schedule_d_tax_refused_even_with_workpaper(self):
        with self.assertRaisesRegex(ValueError, "standalone line 23b"):
            compute(**{**BASE, "schedule_d_tax": "1.00",
                       "schedule_d_builtin_gains_inputs": {
                           "line16": "1", "line17": "1", "schedule_b_line8": "1",
                           "line19": "0", "line22": "0"}})

    def test_refuses_excess_net_passive_income_tax(self):
        with self.assertRaisesRegex(ValueError, "excess net passive"):
            compute(**{**BASE, "excess_net_passive_income_tax": "50.00"})

    def test_passive_income_workpaper_routes_to_line23a_and_combines_with_23b(self):
        result = compute(**{**BASE,
            "excess_net_passive_inputs": {
                "accumulated_e_and_p_at_year_end": True, "gross_receipts": "1000000",
                "passive_investment_income": "400000", "directly_connected_deductions": "40000",
                "taxable_income": "120000"},
            "schedule_d_builtin_gains_inputs": {
                "line16": "100000", "line17": "80000", "schedule_b_line8": "90000",
                "line19": "0", "line22": "0"},
            "estimated_payments": "50000"})
        self.assertEqual(result["23a"], Decimal("25200.00"))
        self.assertEqual(result["23b"], Decimal("16800.00"))
        self.assertEqual(result["23c"], Decimal("42000.00"))
        self.assertEqual(result["26"], Decimal("0.00"))
        self.assertEqual(result["27"], Decimal("8000.00"))

    def test_naked_nonzero_line23a_rejected(self):
        with self.assertRaisesRegex(ValueError, "standalone line 23a"):
            compute(**{**BASE, "excess_net_passive_income_tax": "1.00"})

    def test_nonzero_lifo_or_other_line23c_tax_refused(self):
        for field in ("lifo_recapture_tax", "other_line23c_taxes"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "not built"):
                compute(**{**BASE, field: "1.00"})

    def test_line_23c_is_zero_when_no_refused_taxes(self):
        self.assertEqual(compute(**BASE)["23c"], Decimal("0.00"))

    def test_line_24z_adds_24a_through_24d(self):
        r = compute(**{**BASE, "tax_deposited_7004": "200.00", "fuel_credit": "30.00",
                       "elective_payment_3800": "70.00"})
        self.assertEqual(r["24z"], Decimal("10300.00"))

    def test_overpayment_when_payments_exceed_tax_and_penalty(self):
        r = compute(**BASE)  # 23c 0 + 25 0 vs 24z 10000.00
        self.assertEqual(r["26"], Decimal("0.00"))
        self.assertEqual(r["27"], Decimal("10000.00"))

    def test_amount_owed_when_tax_and_penalty_exceed_payments(self):
        r = compute(**{**BASE, "estimated_payments": "100.00", "estimated_penalty": "250.75"})
        self.assertEqual(r["25"], Decimal("250.75"))
        # 23c 0.00 + 25 250.75 - 24z 100.00 = 150.75 owed
        self.assertEqual(r["26"], Decimal("150.75"))
        self.assertEqual(r["27"], Decimal("0.00"))

    def test_estimated_penalty_line_25_is_reported(self):
        self.assertEqual(compute(**{**BASE, "estimated_penalty": "12.34"})["25"],
                         Decimal("12.34"))


class Form1120SInputTests(unittest.TestCase):
    def test_unknown_or_misspelled_amount_field_refused(self):
        with self.assertRaisesRegex(ValueError, "Unknown Form 1120-S input"):
            compute(**{**BASE, "depreciaton": "5000.00"})

    def test_blank_input_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Missing"):
            compute(**{**BASE, "salaries": None})

    def test_float_input_is_refused(self):
        with self.assertRaises(ValueError):
            compute(**{**BASE, "gross_receipts": 500000.5})

    def test_more_than_two_cents_is_refused(self):
        with self.assertRaises(ValueError):
            compute(**{**BASE, "rents": "6000.001"})

    def test_result_values_are_decimal_with_cents(self):
        r = compute(**BASE)
        for key in ("1c", "3", "6", "21", "22", "23c", "24z", "26", "27"):
            self.assertIsInstance(r[key], Decimal, key)
            self.assertEqual(r[key], r[key].quantize(Decimal("0.01")), key)


if __name__ == "__main__":
    unittest.main()
