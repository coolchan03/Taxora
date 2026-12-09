"""Form 1065 page 1 lines 1a-23 chain. Synthetic amounts only.

Printed 2025 Form 1065 page 1 (references/federal/irs/2025/f1065--2025.pdf):
1c balance; 3 gross profit; 8 total income; 22 total deductions; 23 ordinary business income.
"""
import unittest
from decimal import Decimal

from taxora.form1065_chain import compute, review_record
from taxora.diagnostics import DiagnosticError


BASE = dict(
    gross_receipts="500000.00", returns_allowances="5000.00", cost_of_goods_sold="200000.00",
    ordinary_income_other_partnerships="1000.00", net_farm_profit="0.00",
    net_gain_4797="2000.00", other_income="3000.00",
    salaries="60000.00", guaranteed_payments="0.00", repairs="1500.00", bad_debts="0.00",
    rent="12000.00", taxes_licenses="4000.00", interest="2500.00",
    depreciation_16a="8000.00", depreciation_1125a_16b="0.00", depletion="0.00",
    retirement="0.00", employee_benefits="0.00", energy_efficient_20="0.00",
    other_deductions="5000.00",
)


class Form1065ChainTests(unittest.TestCase):
    def test_review_record(self):
        result = review_record(dict(BASE, k2_k3_required=False))
        self.assertEqual(result["23"], Decimal("208000.00"))

    def test_review_record_rejects_unbounded_shape(self):
        with self.assertRaises(DiagnosticError):
            review_record(BASE)

    def test_lines_1c_2_3(self):
        r = compute(**BASE)
        self.assertEqual(r["1c"], Decimal("495000.00"))
        self.assertEqual(r["2"], Decimal("200000.00"))
        self.assertEqual(r["3"], Decimal("295000.00"))

    def test_total_income_line_8(self):
        r = compute(**BASE)
        # 3 + 4 + 5 + 6 + 7 = 295000 + 1000 + 0 + 2000 + 3000
        self.assertEqual(r["8"], Decimal("301000.00"))

    def test_line_16c_is_16a_less_16b(self):
        cfg = dict(BASE, depreciation_16a="8000.00", depreciation_1125a_16b="1000.00")
        r = compute(**cfg)
        self.assertEqual(r["16c"], Decimal("7000.00"))

    def test_total_deductions_line_22_and_ordinary_income_line_23(self):
        r = compute(**BASE)
        # 9 60000 + 11 1500 + 12 0 + 13 12000 + 14 4000 + 15 2500 + 16c 8000
        # + 17 0 + 18 0 + 19 0 + 21 5000 = 93000
        self.assertEqual(r["22"], Decimal("93000.00"))
        self.assertEqual(r["23"], Decimal("208000.00"))  # 301000 - 93000

    def test_negative_line_4_to_7_losses_allowed(self):
        cfg = dict(BASE, net_gain_4797="-2000.00", ordinary_income_other_partnerships="-500.00")
        r = compute(**cfg)
        # 3 = 295000; 4 = -500; 5 = 0; 6 = -2000; 7 = 3000
        self.assertEqual(r["8"], Decimal("295500.00"))

    def test_exact_decimal_outputs(self):
        r = compute(**BASE)
        for key, value in r.items():
            self.assertIsInstance(value, Decimal, key)

    def test_blank_required_line_refused(self):
        cfg = dict(BASE)
        cfg["salaries"] = None
        with self.assertRaisesRegex(ValueError, "(?i)line 9"):
            compute(**cfg)

    def test_missing_key_refused(self):
        cfg = dict(BASE)
        del cfg["rent"]
        with self.assertRaises(ValueError):
            compute(**cfg)

    def test_guaranteed_payments_are_included_as_reviewed_line_10_deduction(self):
        cfg = dict(BASE, guaranteed_payments="1000.00")
        result = compute(**cfg)
        self.assertEqual(result["10"], Decimal("1000.00"))
        self.assertEqual(result["22"], Decimal("94000.00"))
        self.assertEqual(result["23"], Decimal("207000.00"))

    def test_zero_guaranteed_payments_allowed(self):
        r = compute(**dict(BASE, guaranteed_payments="0.00"))
        self.assertEqual(r["22"], Decimal("93000.00"))

    def test_energy_efficient_deduction_is_included_as_reviewed_line_20_amount(self):
        result = compute(**dict(BASE, energy_efficient_20="250.00"))
        self.assertEqual(result["20"], Decimal("250.00"))
        self.assertEqual(result["22"], Decimal("93250.00"))
        self.assertEqual(result["23"], Decimal("207750.00"))

    def test_k2_k3_refused(self):
        with self.assertRaisesRegex(DiagnosticError, "(?i)K-2") as cm:
            compute(**dict(BASE, k2_k3_required=True))
        self.assertEqual(cm.exception.diagnostic.line, "K-2/K-3")

    def test_k2_k3_false_allowed(self):
        r = compute(**dict(BASE, k2_k3_required=False))
        self.assertEqual(r["23"], Decimal("208000.00"))

    def test_returns_exceeding_gross_refused(self):
        with self.assertRaisesRegex(ValueError, "(?i)line 1b"):
            compute(**dict(BASE, returns_allowances="600000.00"))

    def test_negative_gross_receipts_refused(self):
        with self.assertRaisesRegex(ValueError, "(?i)line 1a"):
            compute(**dict(BASE, gross_receipts="-1.00"))

    def test_depreciation_reduction_cannot_exceed_gross(self):
        with self.assertRaisesRegex(ValueError, "(?i)line 16b"):
            compute(**dict(BASE, depreciation_16a="100.00", depreciation_1125a_16b="200.00"))

    def test_bad_money_string_refused(self):
        with self.assertRaises(ValueError):
            compute(**dict(BASE, rent="12.345"))


if __name__ == "__main__":
    unittest.main()
