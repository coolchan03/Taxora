import unittest
from taxora.state_la import (
    la_status, individual_income_tax, corporate_income_tax, corporate_schedule_h_settlement,
    LaUnsupported, LaInvalidInput,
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
