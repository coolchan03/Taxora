import os
import unittest
from unittest import mock

from taxora.release_scope import STATES_ENV_VAR
from taxora.state_la import (
    la_status, individual_income_tax, corporate_income_tax, corporate_schedule_h_settlement,
    it540_credit_settlement, LaUnsupported, LaInvalidInput,
)


class LaStatusTests(unittest.TestCase):
    def test_2025_individual_and_corporate_are_pinned(self):
        self.assertEqual(la_status("individual", 2025)["status"], "pinned_2025")
        self.assertEqual(la_status("corporate", 2025)["status"], "pinned_2025")

    def test_other_years_are_unsupported_with_diagnostic(self):
        info = la_status("individual", 2026)
        self.assertEqual(info["status"], "unsupported")
        self.assertIn("2026", info["reason"])
        self.assertEqual(la_status("corporate", 2024)["status"], "unsupported")

    def test_unknown_kind_refused(self):
        with self.assertRaises(LaInvalidInput):
            la_status("franchise", 2025)


class LaIndividualTests(unittest.TestCase):
    def test_single_standard_deduction_and_flat_rate(self):
        r = individual_income_tax(2025, 1, 50000)
        self.assertEqual(r["line8"], 12500)
        self.assertEqual(r["line10"], 37500)
        self.assertEqual(r["line11"], 1125)

    def test_joint_standard_deduction(self):
        r = individual_income_tax(2025, 2, 50000)
        self.assertEqual(r["line8"], 25000)
        self.assertEqual(r["line11"], 750)

    def test_excess_federal_itemized_reduces_taxable_income(self):
        r = individual_income_tax(2025, 1, 50000, line9d=5000)
        self.assertEqual(r["line10"], 32500)
        self.assertEqual(r["line11"], 975)

    def test_rounds_half_up_to_nearest_dollar(self):
        # line10 = 50 -> 1.50 -> 2
        self.assertEqual(individual_income_tax(2025, 1, 12550)["line11"], 2)
        # line10 = 17517 -> 525.51 -> 526
        self.assertEqual(individual_income_tax(2025, 1, 30017)["line11"], 526)

    def test_negative_taxable_income_clamps_to_zero(self):
        r = individual_income_tax(2025, 1, 4000)
        self.assertEqual(r["line10"], 0)
        self.assertEqual(r["line11"], 0)

    def test_unknown_filing_status_refused(self):
        with self.assertRaises(LaInvalidInput):
            individual_income_tax(2025, 6, 50000)

    def test_non_integer_inputs_refused(self):
        with self.assertRaises(LaInvalidInput):
            individual_income_tax(2025, 1, 50000.5)
        with self.assertRaises(LaInvalidInput):
            individual_income_tax(2025, 1, True)

    def test_negative_excess_itemized_refused(self):
        with self.assertRaises(LaInvalidInput):
            individual_income_tax(2025, 1, 50000, line9d=-1)

    def test_other_year_refused_with_diagnostic(self):
        with self.assertRaises(LaUnsupported) as ctx:
            individual_income_tax(2026, 1, 50000)
        self.assertIn("2026", str(ctx.exception))

    def test_result_carries_source_lines(self):
        r = individual_income_tax(2025, 1, 50000)
        self.assertIn("IT-540", " ".join(r["sources"]))


class LaCorporateTests(unittest.TestCase):
    def test_flat_5_5_percent_for_2025_periods(self):
        r = corporate_income_tax(2025, 100000)
        self.assertEqual(r["rate"], "0.055")
        self.assertEqual(r["tax"], 5500)

    def test_rounds_half_up(self):
        self.assertEqual(corporate_income_tax(2025, 10)["tax"], 1)  # 0.55 -> 1
        self.assertEqual(corporate_income_tax(2025, 1)["tax"], 0)   # 0.055 -> 0

    def test_negative_taxable_income_gives_zero_with_flag(self):
        r = corporate_income_tax(2025, -5000)
        self.assertEqual(r["tax"], 0)
        self.assertTrue(r["negative_taxable_income"])

    def test_other_period_years_refused(self):
        with self.assertRaises(LaUnsupported):
            corporate_income_tax(2026, 100000)

    def test_non_integer_income_refused(self):
        with self.assertRaises(LaInvalidInput):
            corporate_income_tax(2025, 1000.0)

    def test_schedule_h_priority_credits_and_payments_hand_trace(self):
        # Tax 5,500; priority 1=500 -> 5,000; priority 2=5,200 -> 200 overpayment;
        # priority 3 applies only to remaining tax (zero); refundable amounts total 340.
        r = corporate_income_tax(2025, 100000, schedule_h_inputs={
            "line3_priority1": 500, "line5_priority2": 5200,
            "line8_priority3": 100, "line10b_priority4": 200,
            "line10c_carryforward": 50, "line10d_estimated": 75,
            "line10e_extension": 15,
        })
        schedule = r["schedule_h"]
        self.assertEqual(r["tax"], 5500)
        self.assertEqual(schedule["4"], 5000)
        self.assertEqual(schedule["6"], 0)
        self.assertEqual(schedule["7"], 200)
        self.assertEqual(schedule["9"], 0)
        self.assertEqual(schedule["10F"], 540)
        self.assertEqual(schedule["11"], 540)
        self.assertEqual(schedule["12"], 0)
        self.assertEqual(len(schedule["sources"]), 2)

    def test_schedule_h_computes_tax_due_after_credit_priority(self):
        r = corporate_income_tax(2025, 100000, schedule_h_inputs={
            "line3_priority1": 500, "line5_priority2": 1000,
            "line8_priority3": 250, "line10d_estimated": 1000,
        })["schedule_h"]
        self.assertEqual(r["4"], 5000)
        self.assertEqual(r["6"], 4000)
        self.assertEqual(r["9"], 3750)
        self.assertEqual(r["10F"], 1000)
        self.assertEqual(r["11"], 0)
        self.assertEqual(r["12"], 2750)

    def test_schedule_h_refuses_negative_or_non_integer_amounts(self):
        for field, value in (("line3_priority1", -1), ("line10d_estimated", 1.5),
                             ("line8_priority3", True)):
            with self.subTest(field=field), self.assertRaises(LaInvalidInput):
                corporate_schedule_h_settlement(5000, **{field: value})

    def test_schedule_h_exposed_settlement_accepts_integer_dollar_inputs(self):
        r = corporate_schedule_h_settlement(1000, line3_priority1=100, line5_priority2=200)
        self.assertEqual((r["4"], r["6"], r["7"], r["9"], r["12"]),
                         (900, 700, 0, 700, 700))


if __name__ == "__main__":
    unittest.main()


class LaIt540SettlementTests(unittest.TestCase):
    """Hand-checked against IT-540 instructions 2025 Lines 13 and 18-22 (sha256 b301af5b...)."""

    def test_refundable_credits_exceed_tax_after_priority1(self):
        # Line 13 = 1000 - 200 = 800; Line 18 = 100 + 50 + 20 + 30 = 200;
        # Line 19 = 800 - 200 = 600; Line 20 = 0; Line 21 = min(300, 600) = 300; Line 22 = 300.
        r = it540_credit_settlement(line11_tax=1000, line12_priority1=200,
                                    line14_child_care_refundable=100,
                                    line15_school_readiness_refundable=50,
                                    line16_earned_income=20, line17_other_priority2=30,
                                    line21_priority3_nonrefundable=300)
        self.assertEqual((r["13"], r["18"], r["19"], r["20"], r["21"], r["22"]),
                         (800, 200, 600, 0, 300, 300))

    def test_nonrefundable_schedule_j_limited_by_line19(self):
        # Line 13 = 500; Line 18 = 400; Line 19 = 100; Line 21 = min(0, 100) = 0; Line 22 = 100.
        r = it540_credit_settlement(line11_tax=500, line12_priority1=0,
                                    line14_child_care_refundable=400)
        self.assertEqual((r["13"], r["18"], r["19"], r["20"], r["21"], r["22"]),
                         (500, 400, 100, 0, 0, 100))

    def test_refundable_credits_above_tax_create_line20(self):
        # Line 13 = 300; Line 18 = 500; Line 19 = 0; Line 20 = 200; Line 21 = min(50, 0) = 0; Line 22 = 0.
        r = it540_credit_settlement(line11_tax=300, line12_priority1=0,
                                    line14_child_care_refundable=500,
                                    line21_priority3_nonrefundable=50)
        self.assertEqual((r["13"], r["18"], r["19"], r["20"], r["21"], r["22"]),
                         (300, 500, 0, 200, 0, 0))

    def test_priority1_larger_than_tax_floors_line13_at_zero(self):
        # Line 13 = max(100 - 250, 0) = 0; every later line is zero.
        r = it540_credit_settlement(line11_tax=100, line12_priority1=250,
                                    line21_priority3_nonrefundable=40)
        self.assertEqual((r["13"], r["18"], r["19"], r["20"], r["21"], r["22"]),
                         (0, 0, 0, 0, 0, 0))

    def test_schedule_j_reduces_remaining_liability(self):
        # Line 13 = 2000; Line 18 = 0; Line 19 = 2000; Line 21 = min(1500, 2000) = 1500; Line 22 = 500.
        r = it540_credit_settlement(line11_tax=2000, line12_priority1=0,
                                    line21_priority3_nonrefundable=1500)
        self.assertEqual((r["19"], r["21"], r["22"]), (2000, 1500, 500))

    def test_negative_and_non_integer_amounts_refused(self):
        with self.assertRaises(LaInvalidInput):
            it540_credit_settlement(line11_tax=1000, line12_priority1=-1)
        with self.assertRaises(LaInvalidInput):
            it540_credit_settlement(line11_tax=1000.5, line12_priority1=0)
        with self.assertRaises(LaInvalidInput):
            it540_credit_settlement(line11_tax=1000, line12_priority1=0, line16_earned_income=True)

    def test_switch_off_refuses_the_settlement(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(STATES_ENV_VAR, None)
            with self.assertRaisesRegex(ValueError, "LA state workpaper is not active"):
                it540_credit_settlement(line11_tax=1000, line12_priority1=0)
