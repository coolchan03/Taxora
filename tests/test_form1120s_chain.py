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
    lifo_recapture_tax="0.00", form_4255_tax="0.00",
    estimated_payments="10000.00", tax_deposited_7004="0.00", fuel_credit="0.00",
    elective_payment_3800="0.00", estimated_penalty="0.00",
)
ENPI = dict(gross_receipts="1000000.00", passive_investment_income="400000.00",
            directly_connected_deductions="40000.00", taxable_income="1000000.00")
BUILT_IN_GAINS = dict(line16="100000.00", line17="80000.00", schedule_b_line8="90000.00",
                      line19="20000.00", line22="5000.00")
BASE = {**INCOME, **DEDUCTIONS, **TAX_AND_PAYMENTS,
        "enpi_workpaper": ENPI, "built_in_gains_workpaper": BUILT_IN_GAINS}


class Form1120SIncomeTests(unittest.TestCase):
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
                       "other_income": "0.00"})
        self.assertEqual(r["6"], Decimal("-4000.00"))


class Form1120SDeductionTests(unittest.TestCase):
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
    def test_calculates_enpi_and_built_in_gains_into_line_23c(self):
        r = compute(**BASE)
        # ENPI = 28,350.00; built-in gains = (80,000 - 20,000) x 21% - 5,000 = 7,600;
        # line 23c = 35,950.00.
        self.assertEqual(r["23a"], Decimal("28350.00"))
        self.assertEqual(r["23b"], Decimal("7600.00"))
        self.assertEqual(r["23c"], Decimal("35950.00"))

    def test_refuses_nonzero_lifo_recapture_and_form_4255_until_supported(self):
        with self.assertRaisesRegex(ValueError, "LIFO recapture"):
            compute(**{**BASE, "lifo_recapture_tax": "100.00"})
        with self.assertRaisesRegex(ValueError, "Form 4255"):
            compute(**{**BASE, "form_4255_tax": "100.00"})

    def test_workpapers_are_required_and_prevent_unreviewed_page_totals(self):
        with self.assertRaisesRegex(ValueError, "worksheet inputs are required"):
            compute(**{k: v for k, v in BASE.items() if k != "enpi_workpaper"})

    def test_line_24z_adds_24a_through_24d(self):
        r = compute(**{**BASE, "tax_deposited_7004": "200.00", "fuel_credit": "30.00",
                       "elective_payment_3800": "70.00"})
        self.assertEqual(r["24z"], Decimal("10300.00"))

    def test_overpayment_when_payments_exceed_tax_and_penalty(self):
        r = compute(**{**BASE, "estimated_payments": "50000.00"})
        self.assertEqual(r["26"], Decimal("0.00"))
        self.assertEqual(r["27"], Decimal("14050.00"))

    def test_amount_owed_when_tax_and_penalty_exceed_payments(self):
        r = compute(**{**BASE, "estimated_payments": "100.00", "estimated_penalty": "250.75"})
        self.assertEqual(r["25"], Decimal("250.75"))
        # 35,950.00 + 250.75 - 100.00 = 36,100.75 owed
        self.assertEqual(r["26"], Decimal("36100.75"))
        self.assertEqual(r["27"], Decimal("0.00"))

    def test_estimated_penalty_line_25_is_reported(self):
        self.assertEqual(compute(**{**BASE, "estimated_penalty": "12.34"})["25"],
                         Decimal("12.34"))


class Form1120SInputTests(unittest.TestCase):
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

    def test_gross_receipts_returns_cogs_and_deductions_cannot_be_negative(self):
        for field in ("gross_receipts", "returns_allowances", "cost_of_goods_sold", "rents"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "cannot be negative"):
                compute(**{**BASE, field: "-1.00"})

    def test_payments_credits_and_penalty_cannot_be_negative(self):
        for field in ("estimated_payments", "fuel_credit", "estimated_penalty"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "cannot be negative"):
                compute(**{**BASE, field: "-1.00"})


if __name__ == "__main__":
    unittest.main()
