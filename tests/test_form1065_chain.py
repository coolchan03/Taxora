"""Form 1065 page 1 lines 1a-23 chain. Synthetic amounts only.

Printed 2025 Form 1065 page 1 (references/federal/irs/2025/f1065--2025.pdf):
1c balance; 3 gross profit; 8 total income; 22 total deductions; 23 ordinary business income.
"""
import unittest
from decimal import Decimal

from taxora.form1065_chain import compute


BASE = dict(
    gross_receipts="500000.00", returns_allowances="5000.00", cost_of_goods_sold="200000.00",
    ordinary_income_other_partnerships="1000.00", net_farm_profit="0.00",
    other_pass_through_inputs={"return_period_start": "2025-01-01", "return_period_end": "2025-12-31",
        "sources": [{"name": "Synthetic Partnership", "address": "1 Main St, Austin, TX 78701",
            "ein": "12-3456789", "entity_kind": "partnership", "period_end": "2025-12-31",
            "ordinary_income_loss": "1000.00", "portfolio_income_loss": "0.00",
            "rental_activity_income_loss": "0.00", "is_ptp": False, "basis_limit_reviewed": True}]},
    net_gain_4797="2000.00", other_income="3000.00",
    other_income_inputs={"items": [{"description": "Synthetic business income", "income_type": "other",
        "source_reference": "synthetic-ledger:OTHER-01", "amount": "3000.00",
        "trade_or_business": True, "included_lines_1_to_6": False}]},
    form4797_inputs={"part1": [], "line10": "2000.00"},
    salaries="60000.00", guaranteed_payments="0.00", repairs="1500.00", bad_debts="0.00",
    rent="12000.00", taxes_licenses="4000.00", interest="2500.00",
    depreciation_16a="8000.00", depreciation_1125a_16b="0.00", depletion="0.00",
    retirement="0.00", employee_benefits="0.00", energy_efficient_20="0.00",
    other_deductions="5000.00",
    form1125a_inputs={"line1": "10000.00", "line2": "200000.00", "line3": "0.00",
                      "line4": "0.00", "line5": "0.00", "line7": "10000.00"},
)


class Form1065ChainTests(unittest.TestCase):
    def test_form4797_line17_reconciles_to_form1065_line6(self):
        cfg = dict(BASE, net_gain_4797="1250.00",
                   form4797_inputs={"part1": [], "line10": "1250.00"})
        self.assertEqual(compute(**cfg)["6"], Decimal("1250.00"))

    def test_nonzero_line6_requires_form4797(self):
        cfg = dict(BASE)
        del cfg["form4797_inputs"]
        with self.assertRaisesRegex(ValueError, "requires Form 4797"):
            compute(**cfg)

    def test_nonzero_line5_requires_and_reconciles_schedule_f(self):
        cfg = dict(BASE, net_farm_profit="500.00")
        with self.assertRaisesRegex(ValueError, "requires 2025 Schedule F"):
            compute(**cfg)
        farm = {"income": {"1a": "1000", "1b": "0", "2": "0", "3a": "0", "3b": "0",
                           "4a": "0", "4b": "0", "5a": "0", "5b": "0", "5c": "0",
                           "6a": "0", "6b": "0", "6d": "0", "7": "0", "8": "0"},
                "expenses": {line: "0" for line in (
                    list(map(str, range(10, 21))) + ["21a", "21b"] + list(map(str, range(22, 32)))
                    + [f"32{letter}" for letter in "abcdef"]
                )}}
        cfg["schedule_f_inputs"] = {"method": "cash", **farm}
        with self.assertRaisesRegex(ValueError, "does not reconcile to Schedule F line 34"):
            compute(**cfg)
        cfg["net_farm_profit"] = "1000.00"
        self.assertEqual(compute(**cfg)["5"], Decimal("1000.00"))

    def test_nonzero_line4_requires_reviewed_source_statement(self):
        cfg = dict(BASE)
        del cfg["other_pass_through_inputs"]
        with self.assertRaisesRegex(ValueError, "requires reviewed source statement"):
            compute(**cfg)

    def test_nonzero_line7_requires_itemized_statement(self):
        cfg = dict(BASE)
        del cfg["other_income_inputs"]
        with self.assertRaisesRegex(ValueError, "line 7 requires reviewed type-and-amount statement"):
            compute(**cfg)

    def test_line7_statement_amount_must_reconcile(self):
        cfg = dict(BASE, other_income_inputs={"items": [{"description": "Synthetic business income",
            "income_type": "other", "source_reference": "synthetic-ledger:OTHER-01",
            "amount": "2999.99", "trade_or_business": True, "included_lines_1_to_6": False}]})
        with self.assertRaisesRegex(ValueError, "line 7 does not reconcile"):
            compute(**cfg)

    def test_form4797_line17_mismatch_refused(self):
        cfg = dict(BASE, net_gain_4797="1250.00",
                   form4797_inputs={"part1": [], "line10": "1250.01"})
        with self.assertRaisesRegex(ValueError, "does not reconcile"):
            compute(**cfg)

    def test_form1125a_line8_reconciles_to_form1065_line2(self):
        result = compute(**BASE)
        self.assertEqual(result["2"], Decimal("200000.00"))

    def test_nonzero_line2_requires_form1125a_inputs(self):
        cfg = dict(BASE)
        del cfg["form1125a_inputs"]
        with self.assertRaisesRegex(ValueError, "requires Form 1125-A"):
            compute(**cfg)

    def test_form1125a_line8_mismatch_refuses(self):
        cfg = dict(BASE, form1125a_inputs={"line1": "10000.00", "line2": "200000.00",
            "line3": "0.00", "line4": "0.00", "line5": "0.00", "line7": "9000.00"})
        with self.assertRaisesRegex(ValueError, "does not reconcile"):
            compute(**cfg)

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
        cfg = dict(BASE, net_gain_4797="-2000.00", ordinary_income_other_partnerships="-500.00",
                   form4797_inputs={"part1": [], "line10": "-2000.00"},
                   other_pass_through_inputs={"return_period_start": "2025-01-01", "return_period_end": "2025-12-31",
                       "sources": [{**BASE["other_pass_through_inputs"]["sources"][0],
                                    "ordinary_income_loss": "-500.00"}]})
        r = compute(**cfg)
        # 3 = 295000; 4 = -500; 5 = 0; 6 = -2000; 7 = 3000
        self.assertEqual(r["8"], Decimal("295500.00"))

    def test_section_1231_gain_or_loss_stays_off_line_6(self):
        # f4797 (2025) line 7: partnerships report line 7 on Schedule K line 10 and skip
        # lines 8, 9, 11 and 12, so a Part I gain or loss never reaches page 1 line 6.
        cfg = dict(BASE, net_gain_4797="0.00",
                   form4797_inputs={"part1": [{"proceeds": "0", "cost": "2000"}]})
        self.assertEqual(compute(**cfg)["6"], Decimal("0.00"))
        cfg["net_gain_4797"] = "-2000.00"
        with self.assertRaisesRegex(ValueError, "line 17"):
            compute(**cfg)
        cfg = dict(BASE, form4797_inputs={"part1": [], "line10": "2000.00", "line8": "100.00"})
        with self.assertRaisesRegex(ValueError, "line 8"):
            compute(**cfg)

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

    def test_guaranteed_payments_flow_to_line22_and_23(self):
        r = compute(**dict(BASE, guaranteed_payments="1000.00"))
        base = compute(**BASE)
        self.assertEqual(r["10"], Decimal("1000.00"))
        self.assertEqual(r["22"], base["22"] + Decimal("1000.00"))
        self.assertEqual(r["23"], base["23"] - Decimal("1000.00"))

    def test_negative_guaranteed_payments_refused(self):
        with self.assertRaisesRegex(ValueError, "guaranteed payments cannot be negative"):
            compute(**dict(BASE, guaranteed_payments="-1.00"))

    def test_zero_guaranteed_payments_allowed(self):
        r = compute(**dict(BASE, guaranteed_payments="0.00"))
        self.assertEqual(r["22"], Decimal("93000.00"))

    def test_form7205_building_amount_routes_to_line20_and_total_deductions(self):
        building={"energy_savings_pct":"54","box_1d_checked":True,
                  "building_sqft":"10000","eep_cost":"100000"}
        r=compute(**dict(BASE, energy_efficient_20="58100.00"),form7205_buildings=[building])
        self.assertEqual(r["20"],Decimal("58100.00"))
        self.assertEqual(r["22"],Decimal("151100.00"))
        self.assertEqual(r["23"],Decimal("149900.00"))

    def test_multiple_form7205_buildings_sum_and_reconcile_to_line20(self):
        common={"energy_savings_pct":"54","box_1d_checked":True,"building_sqft":"10000"}
        buildings=[dict(common,eep_cost="100000"),dict(common,eep_cost="100000",owner_share_pct="50")]
        r=compute(**dict(BASE, energy_efficient_20="87150.00"),form7205_buildings=buildings)
        self.assertEqual(r["20"],Decimal("87150.00"))
        with self.assertRaisesRegex(ValueError,"line 20"):
            compute(**dict(BASE, energy_efficient_20="87149.99"),form7205_buildings=buildings)

    def test_nonzero_form7205_control_requires_building_workpaper(self):
        with self.assertRaisesRegex(ValueError, "(?i)line 20"):
            compute(**dict(BASE, energy_efficient_20="250.00"))

    def test_k2_k3_refused(self):
        with self.assertRaisesRegex(ValueError, "(?i)K-2"):
            compute(**dict(BASE, k2_k3_required=True))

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

    def test_unknown_or_misspelled_input_refused(self):
        with self.assertRaisesRegex(ValueError, "Unknown Form 1065 input"):
            compute(**dict(BASE, rents="1.00"))


if __name__ == "__main__":
    unittest.main()
