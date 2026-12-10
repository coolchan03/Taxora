"""Form 1120-S (2025) Schedule K line 18, Schedule M-1, M-2 and Schedule L tie-outs.

Synthetic amounts only. Captions pinned to IRS f1120s--2025.pdf (local references copy).
"""
import unittest
from decimal import Decimal

from taxora.form1120s_schedules import (
    k_line18,
    tie_k1_ordinary_to_line22,
    m1_reconcile,
    m1_tie_to_k18,
    m2_roll_forward,
    tie_schedule_l_1120s,
)


class ScheduleKLine18Tests(unittest.TestCase):
    def test_line18_is_lines_1_to_10_less_11_to_12e_and_16f(self):
        items = {k: "0.00" for k in ("1", "2", "3c", "4", "5a", "6", "7", "8a", "9", "10",
                                     "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        items.update({"1": "100000.00", "4": "500.00", "5a": "200.00", "8a": "1000.00",
                      "11": "3000.00", "12a": "700.00", "16f": "50.00"})
        self.assertEqual(k_line18(items), Decimal("97950.00"))

    def test_missing_printed_line_is_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            k_line18({"1": "10.00"})

    def test_invalid_amount_is_refused(self):
        with self.assertRaises(ValueError):
            k_line18({"1": "abc"})

    def test_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            k_line18({"99": "1.00"})


class ScheduleM1Tests(unittest.TestCase):
    def test_m1_lines_4_7_and_result(self):
        out = m1_reconcile(
            net_income_per_books="90000.00",
            income_k_not_books="500.00",
            expenses_books_not_k="2000.00",
            income_books_not_k="0.00",
            deductions_k_not_books="1000.00",
        )
        self.assertEqual(out["4"], Decimal("92500.00"))
        self.assertEqual(out["7"], Decimal("1000.00"))
        self.assertEqual(out["result"], Decimal("91500.00"))

    def test_tie_passes_when_result_equals_k_line18(self):
        self.assertEqual(m1_tie_to_k18(Decimal("91500.00"), "91500.00"), [])

    def test_tie_blocks_when_result_differs_from_k_line18(self):
        diags = m1_tie_to_k18(Decimal("91500.00"), "91000.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].severity, "blocker")


class ScheduleM2Tests(unittest.TestCase):
    def test_roll_forward_end_balance(self):
        end = m2_roll_forward(
            beginning="10000.00", ordinary_income="5000.00", other_additions="0.00",
            loss="0.00", other_reductions="200.00", distributions="3000.00")
        self.assertEqual(end, Decimal("11800.00"))

    def test_loss_and_reductions_are_subtracted(self):
        end = m2_roll_forward(
            beginning="10000.00", ordinary_income="0.00", other_additions="0.00",
            loss="4000.00", other_reductions="1000.00", distributions="500.00")
        self.assertEqual(end, Decimal("4500.00"))

    def test_missing_input_is_refused(self):
        with self.assertRaises(ValueError):
            m2_roll_forward(beginning=None, ordinary_income="0.00", other_additions="0.00",
                            loss="0.00", other_reductions="0.00", distributions="0.00")


class ScheduleL1120STests(unittest.TestCase):
    def test_balanced_schedule_passes(self):
        ok, diags = tie_schedule_l_1120s(
            assets={"cash": "1000.00"},
            liabilities={"accounts_payable": "400.00"},
            equity={"capital_stock": "100.00", "retained_earnings": "500.00"},
        )
        self.assertTrue(ok)
        self.assertEqual(diags, [])

    def test_unbalanced_schedule_blocks(self):
        ok, diags = tie_schedule_l_1120s(
            assets={"cash": "1000.00"},
            liabilities={"accounts_payable": "400.00"},
            equity={"capital_stock": "100.00"},
        )
        self.assertFalse(ok)
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].severity, "blocker")


if __name__ == "__main__":
    unittest.main()


class K1ToLine22TieTests(unittest.TestCase):
    def test_matching_box1_total_has_no_diagnostics(self):
        self.assertEqual(tie_k1_ordinary_to_line22("-500.00", "-500.00"), [])

    def test_mismatch_names_line22_and_box1(self):
        diags = tie_k1_ordinary_to_line22("1000.00", "990.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].form, "Form 1120-S")
        self.assertEqual(diags[0].line, "22 / K-1 box 1")

    def test_blank_input_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            tie_k1_ordinary_to_line22(None, "0.00")
