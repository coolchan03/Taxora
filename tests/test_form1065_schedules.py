"""Form 1065 (2025) Schedules L, M-1, M-2 tie-outs and Schedule K-1 print model.

Synthetic amounts only. Line numbers pinned to the printed 2025 Form 1065 (irs-prior f1065--2025.pdf)
and printed 2025 Schedule K-1 (irs-prior f1065sk1--2025.pdf); see notes/item-5-3.md.
"""
import unittest
from decimal import Decimal

from taxora.form1065_schedules import (
    K1_BOX_CAPTIONS,
    K1_BUILT_BOXES,
    build_k1_print,
    aggregate_k1_amounts,
    schedule_k_from_k1,
    m1_1065,
    m2_1065,
    tie_k1_capital_to_m2,
    tie_m1_to_analysis,
    tie_m2_line3_to_m1,
    tie_schedule_l_1065,
    review_schedule_record,
)
from taxora.diagnostics import DiagnosticError


class ScheduleL1065Tests(unittest.TestCase):
    def test_balanced_schedule_has_no_diagnostics(self):
        ok, diags = tie_schedule_l_1065({"cash": "1000.00"}, {"ap": "400.00"}, {"capital": "600.00"})
        self.assertTrue(ok)
        self.assertEqual(diags, [])

    def test_mismatch_names_1065_lines_14_and_22(self):
        ok, diags = tie_schedule_l_1065({"cash": "1200.00"}, {"ap": "1150.00"}, {})
        self.assertFalse(ok)
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].form, "Schedule L")
        self.assertEqual(diags[0].line, "14 / 22")
        self.assertIn("difference 50.00", diags[0].message)

    def test_review_schedule_record_returns_json_safe_reviewed_lines(self):
        record = {
            "schedule_l": {"assets": {"cash": "1000.00"},
                           "liabilities": {"ap": "400.00"},
                           "capital": {"capital": "600.00"}},
            "m1": {"net_income_per_books": "100.00", "income_on_k_not_books": "10.00",
                   "guaranteed_payments": "5.00", "expenses_on_books_not_on_k": "2.00",
                   "tax_exempt_interest": "4.00", "deductions_on_k_not_books": "20.00"},
            "m2": {"beginning": "1000.00", "contrib_cash": "100.00", "contrib_property": "0.00",
                   "net_income": "250.25", "other_increases": "10.00", "distributions_cash": "50.00",
                   "distributions_property": "5.25", "other_decreases": "20.00"},
            "k1_partners": [{"1": "100.00", "4a": "2.00", "4b": "3.00"}],
        }
        result = review_schedule_record(record)
        self.assertEqual(result["schedule_l"]["balanced"], True)
        self.assertEqual(result["m1"]["9"], "93.00")
        self.assertEqual(result["m2"]["9"], "1285.00")
        self.assertEqual(result["schedule_k"]["1"], "100.00")

    def test_review_schedule_record_refuses_unknown_k1_box(self):
        with self.assertRaises(DiagnosticError):
            review_schedule_record({"k1_partners": [{"ZZ": "1.00"}]})


class ScheduleM1_1065Tests(unittest.TestCase):
    def test_line_arithmetic_matches_printed_structure(self):
        r = m1_1065("100.00", "10.00", "5.00", "2.00", "4.00", "20.00")
        self.assertEqual(r["5"], Decimal("117.00"))   # 1 through 4
        self.assertEqual(r["8"], Decimal("24.00"))    # 6 + 7
        self.assertEqual(r["9"], Decimal("93.00"))    # 5 - 8

    def test_net_loss_on_line_1_is_allowed(self):
        r = m1_1065("-50.00", "0", "0", "0", "0", "0")
        self.assertEqual(r["9"], Decimal("-50.00"))

    def test_blank_input_refused_not_zeroed(self):
        with self.assertRaises(DiagnosticError):
            m1_1065("1.00", None, "0", "0", "0", "0")

    def test_tie_to_analysis_line_1(self):
        self.assertEqual(tie_m1_to_analysis(Decimal("93.00"), "93.00"), [])
        diags = tie_m1_to_analysis(Decimal("93.00"), "100.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].line, "9 / Analysis line 1")


class ScheduleM2_1065Tests(unittest.TestCase):
    def test_roll_forward_uses_printed_line_numbers(self):
        r = m2_1065(
            beginning="1000.00", contrib_cash="100.00", contrib_property="0.00",
            net_income="250.25", other_increases="10.00", distributions_cash="50.00",
            distributions_property="5.25", other_decreases="20.00",
        )
        self.assertEqual(r["5"], Decimal("1360.25"))  # 1 + 2a + 2b + 3 + 4
        self.assertEqual(r["8"], Decimal("75.25"))    # 6a + 6b + 7
        self.assertEqual(r["9"], Decimal("1285.00"))  # 5 - 8

    def test_deficit_ending_balance_reported_not_refused(self):
        r = m2_1065("0", "0", "0", "-500.00", "0", "0", "0", "0")
        self.assertEqual(r["9"], Decimal("-500.00"))

    def test_negative_distribution_refused(self):
        with self.assertRaises(ValueError):
            m2_1065("0", "0", "0", "0", "0", "-1.00", "0", "0")

    def test_blank_input_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            m2_1065("0", None, "0", "0", "0", "0", "0", "0")

    def test_tie_line3_to_m1_line9(self):
        self.assertEqual(tie_m2_line3_to_m1(Decimal("113.00"), "113.00"), [])
        self.assertEqual(len(tie_m2_line3_to_m1(Decimal("113.00"), "99.00")), 1)

    def test_tie_line9_to_sum_of_k1_ending_capital(self):
        self.assertEqual(tie_k1_capital_to_m2(Decimal("1285.00"), "1285.00"), [])
        diags = tie_k1_capital_to_m2(Decimal("1285.00"), "1200.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].form, "Schedule M-2")
        self.assertEqual(diags[0].line, "9 / K-1 item L")


class ScheduleK1PrintTests(unittest.TestCase):
    def test_supported_k1_amounts_aggregate_across_partners(self):
        totals = aggregate_k1_amounts([{"1": "100.00", "2": "25.00"},
                                       {"1": "-40.00", "2": "5.00"}])
        self.assertEqual(totals, {"1": Decimal("60.00"), "2": Decimal("30.00")})

    def test_k1_aggregation_refuses_unbuilt_or_empty_inputs(self):
        with self.assertRaises(DiagnosticError):
            aggregate_k1_amounts([])
        with self.assertRaises(DiagnosticError) as ctx:
            aggregate_k1_amounts([{"11": "1.00"}])
        self.assertEqual(ctx.exception.diagnostic.line, "K-1 box 11")

    def test_supported_k1_boxes_map_to_schedule_k_lines(self):
        result = schedule_k_from_k1([{"1": "100", "3": "20", "4a": "5", "12": "7"},
                                     {"1": "-10", "3": "2", "4a": "3", "12": "1"}])
        self.assertEqual(result["1"], Decimal("90.00"))
        self.assertEqual(result["3c"], Decimal("22.00"))
        self.assertEqual(result["4a"], Decimal("8.00"))
        self.assertEqual(result["12"], Decimal("8.00"))

    def test_captions_are_the_printed_2025_box_captions(self):
        self.assertEqual(K1_BOX_CAPTIONS["1"], "Ordinary business income (loss)")
        self.assertEqual(K1_BOX_CAPTIONS["4c"], "Total guaranteed payments")
        self.assertEqual(K1_BOX_CAPTIONS["9c"], "Unrecaptured section 1250 gain")
        self.assertEqual(K1_BOX_CAPTIONS["10"], "Net section 1231 gain (loss)")

    def test_rows_follow_form_order_with_caption_and_amount(self):
        model = build_k1_print({"2": "0", "1": "-1250.5", "4c": "300.00"})
        self.assertEqual([r.box for r in model.rows], ["1", "2", "4c"])
        self.assertEqual(model.rows[0].caption, "Ordinary business income (loss)")
        self.assertEqual(str(model.rows[0].amount), "-1250.50")

    def test_guaranteed_payment_total_is_derived_from_components(self):
        model = build_k1_print({"4a": "10.00", "4b": "5.00"})
        row = next(item for item in model.rows if item.box == "4c")
        self.assertEqual(row.amount, Decimal("15.00"))

    def test_guaranteed_payment_total_mismatch_is_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            aggregate_k1_amounts([{"4a": "10.00", "4b": "5.00", "4c": "20.00"}])
        self.assertEqual(ctx.exception.diagnostic.line, "K-1 partner 1 box 4c")

    def test_unbuilt_box_refused(self):
        for box in ("11", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23"):
            with self.assertRaises(DiagnosticError, msg=box):
                build_k1_print({box: "1.00"})

    def test_unknown_box_refused(self):
        with self.assertRaises(DiagnosticError):
            build_k1_print({"99": "1.00"})

    def test_blank_amount_refused_not_zeroed(self):
        with self.assertRaises(DiagnosticError):
            build_k1_print({"1": None})

    def test_built_boxes_all_have_captions(self):
        self.assertTrue(K1_BUILT_BOXES)
        for box in K1_BUILT_BOXES:
            self.assertIn(box, K1_BOX_CAPTIONS)


if __name__ == "__main__":
    unittest.main()
