"""Form 1120-S (2025) Schedule K line 18, Schedule M-1, M-2 and Schedule L tie-outs.

Synthetic amounts only. Captions pinned to IRS f1120s--2025.pdf (local references copy).
"""
import unittest
from decimal import Decimal

from taxora.form1120s_schedules import (
    k_income_deduction_subtotal,
    k_income_loss_reconciliation,
    tie_k1_ordinary_to_line22,
    m1_reconcile,
    m1_tie_to_k18,
    m2_roll_forward,
    m2_roll_forward_all_columns,
    tie_schedule_l_1120s,
)


class ScheduleKLine18Tests(unittest.TestCase):
    def test_form_line18_formula_excludes_credits_and_other_separately_reported_items(self):
        items = {k: "0.00" for k in ("1", "2", "3a", "3b", "3c", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "10",
                                     "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        items.update({"1": "100000.00", "3a": "100.00", "3b": "50.00", "4": "500.00", "5a": "200.00", "5b": "75.00",
                      "8a": "1000.00", "8b": "25.00", "8c": "10.00",
                      "11": "3000.00", "12a": "700.00", "16f": "50.00"})
        # IRS 2025 Form 1120-S states line 18 combines lines 1-10 and
        # subtracts lines 11-12e and 16f. The printed credits and lines 16a/c
        # are not added to this line.
        self.assertEqual(k_income_loss_reconciliation(items), Decimal("98210.00"))
        self.assertEqual(k_income_deduction_subtotal(items), Decimal("98210.00"))

    def test_missing_printed_line_is_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            k_income_deduction_subtotal({"1": "10.00"})

    def test_each_multiline_income_subline_is_required(self):
        items = {k: "0.00" for k in ("1", "2", "3a", "3b", "3c", "4", "5a", "5b", "6", "7", "8a", "8b", "8c", "9", "10",
                                     "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        for line in ("3a", "3b", "5b", "8b", "8c"):
            incomplete = dict(items)
            del incomplete[line]
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, f"line {line}"):
                k_income_deduction_subtotal(incomplete)

    def test_invalid_amount_is_refused(self):
        with self.assertRaises(ValueError):
            k_income_deduction_subtotal({"1": "abc"})

    def test_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            k_income_deduction_subtotal({"99": "1.00"})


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

    def test_negative_loss_reduction_or_distribution_magnitude_refused(self):
        base = dict(beginning="100", ordinary_income="0", other_additions="0",
                    loss="0", other_reductions="0", distributions="0")
        for field in ("loss", "other_reductions", "distributions"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "nonnegative"):
                m2_roll_forward(**dict(base, **{field: "-1"}))

    def test_all_four_columns_calculate_lines6_and8_independently(self):
        columns = {
            "a": {"1": "0", "2": "10000", "3": "20000", "4": "0", "5": "36000", "7": "0"},
            "b": {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"},
            "c": {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"},
            "d": {"1": "0", "2": "0", "3": "5000", "4": "0", "5": "0", "7": "5000"},
        }
        result = m2_roll_forward_all_columns(columns)
        self.assertEqual(result["a"]["6"], Decimal("-6000.00"))
        self.assertEqual(result["a"]["8"], Decimal("-6000.00"))
        self.assertEqual(result["c"]["6"], Decimal("0.00"))
        self.assertEqual(result["c"]["8"], Decimal("0.00"))
        self.assertEqual(result["d"]["8"], Decimal("0.00"))

    def test_all_column_inputs_are_complete_and_exact(self):
        columns = {c: {k: "0.00" for k in ("1", "2", "3", "4", "5", "7")} for c in "abcd"}
        for bad in (
            {**columns, "e": columns["a"]},
            {**columns, "a": {"1": "0"}},
            {**columns, "d": {**columns["d"], "7": "0.001"}},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m2_roll_forward_all_columns(bad)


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
