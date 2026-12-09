"""Form 1120-S (2025) Schedule K line 18, Schedule M-1, M-2 and Schedule L tie-outs.

Synthetic amounts only. Captions pinned to IRS f1120s--2025.pdf (local references copy).
"""
import unittest
from decimal import Decimal

from taxora.form1120s_schedules import (
    k_line18,
    m1_reconcile,
    m1_tie_to_k18,
    m2_roll_forward,
    m2_roll_forward_columns,
    tie_schedule_l_1120s,
    review_schedule_record,
)
from taxora.diagnostics import DiagnosticError


class ScheduleReviewRecordTests(unittest.TestCase):
    def test_review_schedule_record_returns_json_safe_schedule_outputs(self):
        zeros = {key: "0.00" for key in ("1", "2", "3c", "4", "5a", "6", "7", "8a", "9", "10",
                                          "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        columns = {column: {key: "0.00" for key in (
            "beginning", "ordinary_income", "other_additions", "loss", "other_reductions", "distributions")}
                   for column in ("a", "b", "c", "d")}
        result = review_schedule_record({
            "schedule_k": zeros,
            "schedule_l": {"assets": {"cash": "100.00"},
                            "liabilities": {"ap": "40.00"}, "equity": {"capital": "60.00"}},
            "schedule_m1": {"net_income_per_books": "0.00", "income_k_not_books": "0.00",
                            "expenses_books_not_k": "0.00", "income_books_not_k": "0.00",
                            "deductions_k_not_books": "0.00"},
            "schedule_m2": columns,
        })
        self.assertEqual(result["schedule_k"]["18"], "0.00")
        self.assertEqual(result["schedule_m1"]["result"], "0.00")
        self.assertEqual(result["schedule_m2"]["a"], "0.00")
        self.assertTrue(result["schedule_l"]["balanced"])

    def test_review_schedule_record_rejects_unknown_schedule_k_line(self):
        with self.assertRaises(DiagnosticError):
            review_schedule_record({"schedule_k": {"99": "1.00"}})

    def test_review_schedule_record_accepts_reviewed_k1_summary(self):
        result = review_schedule_record({"k1": {
            "lines": {"1": "100.00"}, "shareholder": "Synthetic Holder",
            "entity_name": "Synthetic S Corp", "ein": "00-0000000",
        }})
        self.assertIn("Ordinary business income (loss)", result["k1"])
        self.assertIn("100.00", result["k1"])


class ScheduleKLine18Tests(unittest.TestCase):
    def test_line18_is_lines_1_to_10_less_11_to_12e_and_16f(self):
        items = {k: "0.00" for k in ("1", "2", "3c", "4", "5a", "6", "7", "8a", "9", "10",
                                     "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        items.update({"1": "100000.00", "4": "500.00", "5a": "200.00", "8a": "1000.00",
                      "11": "3000.00", "12a": "700.00", "16f": "50.00"})
        self.assertEqual(k_line18(items), Decimal("97950.00"))

    def test_missing_printed_line_is_refused_not_zeroed(self):
        with self.assertRaises(DiagnosticError):
            k_line18({"1": "10.00"})

    def test_invalid_amount_is_refused(self):
        with self.assertRaises(DiagnosticError):
            k_line18({"1": "abc"})

    def test_unknown_key_is_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            k_line18({"99": "1.00"})
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1120-S")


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

    def test_all_four_m2_columns_roll_forward_independently(self):
        columns = {
            column: dict(beginning="100.00", ordinary_income="20.00",
                         other_additions="5.00", loss="0.00",
                         other_reductions="2.00", distributions="3.00")
            for column in ("a", "b", "c", "d")
        }
        result = m2_roll_forward_columns(columns)
        self.assertEqual(set(result), {"a", "b", "c", "d"})
        self.assertEqual(result["a"], Decimal("120.00"))

    def test_m2_columns_require_all_four_printed_columns(self):
        with self.assertRaises(DiagnosticError):
            m2_roll_forward_columns({"a": dict(beginning="0", ordinary_income="0",
                                                other_additions="0", loss="0",
                                                other_reductions="0", distributions="0")})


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
