"""Form 1065 (2025) Schedules L, M-1, M-2 tie-outs and Schedule K-1 print model.

Synthetic amounts only. Line numbers pinned to the printed 2025 Form 1065 (irs-prior f1065--2025.pdf)
and printed 2025 Schedule K-1 (irs-prior f1065sk1--2025.pdf); see notes/item-5-3.md.
"""
import unittest
import hashlib
from decimal import Decimal
from pathlib import Path

from taxora.form1065_schedules import (
    K1_BOX_CAPTIONS,
    K1_BUILT_BOXES,
    K1_ITEM_L_CAPTIONS,
    build_k1_print,
    k1_item_l_capital,
    k1_total_guaranteed_payments,
    m1_1065,
    m2_1065,
    schedule_k_1065,
    tie_k1_capital_to_m2,
    tie_k1_guaranteed_to_schedule_k,
    tie_k1_ordinary_to_line23,
    tie_m1_to_analysis,
    tie_m2_line3_to_m1,
    tie_schedule_l_1065,
    schedule_l_1065,
    total_receipts_1065,
    m3_required_1065,
    small_partnership_exception_1065,
    adjusted_total_assets_1065,
)
from taxora.reference_files import reference_path


class ScheduleL1065Tests(unittest.TestCase):
    def test_printed_line_totals_and_balance_are_computed(self):
        assets = {line: "0" for line in ("1", "2a", "2b", "3", "4", "5", "6", "7a", "7b",
                                           "8", "9a", "9b", "10a", "10b", "11", "12a", "12b", "13")}
        assets.update({"1": "1000", "2a": "500", "2b": "50", "3": "200",
                       "9a": "1000", "9b": "200", "11": "100"})
        liabilities = {line: "0" for line in ("15", "16", "17", "18", "19a", "19b", "20", "21")}
        liabilities.update({"15": "400", "21": "2150"})
        result = schedule_l_1065(assets=assets, liabilities_capital=liabilities)
        self.assertEqual(result["lines"]["2"], Decimal("450.00"))
        self.assertEqual(result["lines"]["9"], Decimal("800.00"))
        self.assertEqual(result["lines"]["14"], Decimal("2550.00"))
        self.assertEqual(result["lines"]["22"], Decimal("2550.00"))
        self.assertTrue(result["balanced"])
        self.assertEqual(result["diagnostics"], [])

    def test_schedule_l_rejects_missing_and_excess_contra_amounts(self):
        assets = {line: "0" for line in ("1", "2a", "2b", "3", "4", "5", "6", "7a", "7b",
                                           "8", "9a", "9b", "10a", "10b", "11", "12a", "12b", "13")}
        liabilities = {line: "0" for line in ("15", "16", "17", "18", "19a", "19b", "20", "21")}
        with self.assertRaisesRegex(ValueError, "require every printed"):
            schedule_l_1065(assets={"1": "0"}, liabilities_capital=liabilities)
        assets.update({"2a": "1", "2b": "2"})
        with self.assertRaisesRegex(ValueError, "contra-asset"):
            schedule_l_1065(assets=assets, liabilities_capital=liabilities)

    def test_schedule_l_reports_line14_to_line22_difference(self):
        assets = {line: "0" for line in ("1", "2a", "2b", "3", "4", "5", "6", "7a", "7b",
                                           "8", "9a", "9b", "10a", "10b", "11", "12a", "12b", "13")}
        liabilities = {line: "0" for line in ("15", "16", "17", "18", "19a", "19b", "20", "21")}
        assets["1"] = "1000"
        liabilities["21"] = "900"
        result = schedule_l_1065(assets=assets, liabilities_capital=liabilities)
        self.assertFalse(result["balanced"])
        self.assertEqual(result["diagnostics"][0].line, "14 / 22")
        self.assertIn("difference 100.00", result["diagnostics"][0].message)


class Form1065ScheduleBAndM3Tests(unittest.TestCase):
    def setUp(self):
        self.receipts = {line: "0" for line in (
            "1a", "4", "5", "6", "7", "K.3a", "K.5", "K.6a", "K.7", "K.8",
            "K.9a", "K.10", "K.11", "8825.2", "8825.21", "8825.22a",
        )}

    def test_schedule_b_question4_exception_all_conditions_met(self):
        self.receipts["1a"] = "249999.99"
        result = small_partnership_exception_1065(
            total_assets_end="999999.99", total_receipt_components=self.receipts,
            schedules_k1_timely=True, m2_distributions_cash="0", m2_distributions_property="0",
            m2_net_income_loss="0", m2_other_decreases="0", m2_other_increases="0",
            total_k1_liabilities="0",
            reportable_entity_partner_50_percent=False,
        )
        self.assertTrue(result["schedule_b_question4_yes"])
        self.assertEqual(result["total_receipts"], Decimal("249999.99"))

    def test_schedule_b_question4_limits_are_strict(self):
        for amount, expected in (("250000", False), ("1000000", False)):
            with self.subTest(amount=amount):
                receipts = dict(self.receipts)
                assets = "999999"
                if amount == "250000":
                    receipts["1a"] = amount
                else:
                    assets = amount
                result = small_partnership_exception_1065(
                    total_assets_end=assets, total_receipt_components=receipts,
                    schedules_k1_timely=True, m2_distributions_cash="0", m2_distributions_property="0",
                    m2_net_income_loss="0", m2_other_decreases="0", m2_other_increases="0",
                    total_k1_liabilities="0",
                    reportable_entity_partner_50_percent=False,
                )
                self.assertEqual(result["schedule_b_question4_yes"], expected)

    def test_schedule_b_question4_requires_timely_k1s_and_no_required_m3(self):
        result = small_partnership_exception_1065(
            total_assets_end="100", total_receipt_components=self.receipts,
            schedules_k1_timely=False, m2_distributions_cash="0", m2_distributions_property="0",
            m2_net_income_loss="0", m2_other_decreases="0", m2_other_increases="0",
            total_k1_liabilities="0",
            reportable_entity_partner_50_percent=False,
        )
        self.assertFalse(result["schedule_b_question4_yes"])
        result = small_partnership_exception_1065(
            total_assets_end="100", total_receipt_components=self.receipts,
            schedules_k1_timely=True, m2_distributions_cash="10000000", m2_distributions_property="0",
            m2_net_income_loss="0", m2_other_decreases="0", m2_other_increases="0",
            total_k1_liabilities="0",
            reportable_entity_partner_50_percent=False,
        )
        self.assertTrue(result["schedule_m3_requirement"]["required"])
        self.assertFalse(result["schedule_b_question4_yes"])

    def test_adjusted_total_assets_worksheet_handles_losses_and_liabilities_floor(self):
        result = adjusted_total_assets_1065(
            schedule_l_end_assets="7500000", m2_distributions_cash="3000000",
            m2_distributions_property="0", m2_net_income_loss="-3000000",
            m2_other_decreases="0", m2_other_increases="0", total_k1_liabilities="5000000",
        )
        self.assertEqual(result["6"], Decimal("13500000.00"))
        self.assertEqual(result["8"], Decimal("13500000.00"))
        liability_floor = adjusted_total_assets_1065(
            schedule_l_end_assets="7500000", m2_distributions_cash="1500000",
            m2_distributions_property="0", m2_net_income_loss="0",
            m2_other_decreases="0", m2_other_increases="0", total_k1_liabilities="11000000",
        )
        self.assertEqual(liability_floor["6"], Decimal("9000000.00"))
        self.assertEqual(liability_floor["8"], Decimal("11000000.00"))

    def test_adjusted_total_assets_adds_back_negative_m2_line4_adjustment(self):
        result = adjusted_total_assets_1065(
            schedule_l_end_assets="7500000", m2_distributions_cash="0",
            m2_distributions_property="0", m2_net_income_loss="0",
            m2_other_decreases="0", m2_other_increases="-3000000",
            total_k1_liabilities="5000000",
        )
        self.assertEqual(result["5"], Decimal("3000000.00"))
        self.assertEqual(result["8"], Decimal("10500000.00"))

    def test_m3_requirement_uses_inclusive_thresholds_and_partner_test(self):
        checks = (
            ({"schedule_l_end_assets": "10000000", "adjusted_total_assets": "0",
              "total_receipts": "0", "reportable_entity_partner_50_percent": False}, "schedule_l_assets"),
            ({"schedule_l_end_assets": "0", "adjusted_total_assets": "10000000",
              "total_receipts": "0", "reportable_entity_partner_50_percent": False}, "adjusted_total_assets"),
            ({"schedule_l_end_assets": "0", "adjusted_total_assets": "0",
              "total_receipts": "35000000", "reportable_entity_partner_50_percent": False}, "total_receipts"),
            ({"schedule_l_end_assets": "0", "adjusted_total_assets": "0",
              "total_receipts": "0", "reportable_entity_partner_50_percent": True}, "reportable_entity_partner_50_percent"),
        )
        for args, reason in checks:
            with self.subTest(reason=reason):
                result = m3_required_1065(**args)
                self.assertTrue(result["required"])
                self.assertTrue(result["tests"][reason])

    def test_total_receipts_requires_all_printed_components(self):
        with self.assertRaisesRegex(ValueError, "require every listed"):
            total_receipts_1065({"1a": "100"})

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
        with self.assertRaises(ValueError):
            m1_1065("1.00", None, "0", "0", "0", "0")

    def test_tie_to_analysis_line_1(self):
        self.assertEqual(tie_m1_to_analysis(Decimal("93.00"), "93.00"), [])
        diags = tie_m1_to_analysis(Decimal("93.00"), "100.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].line, "9 / Analysis line 1")

    def test_printed_detail_lines_4a_4b_and_7a_are_preserved(self):
        r = m1_1065(
            net_income_per_books="100.00", income_on_k_not_books="10.00",
            guaranteed_payments="5.00", tax_exempt_interest="4.00",
            depreciation_book_not_k="7.00", travel_entertainment_book_not_k="2.00",
            depreciation_k_not_book="20.00",
        )
        self.assertEqual(r["4a"], Decimal("7.00"))
        self.assertEqual(r["4b"], Decimal("2.00"))
        self.assertEqual(r["4"], Decimal("9.00"))
        self.assertEqual(r["7a"], Decimal("20.00"))
        self.assertEqual(r["5"], Decimal("124.00"))
        self.assertEqual(r["8"], Decimal("24.00"))
        self.assertEqual(r["9"], Decimal("100.00"))

    def test_aggregate_and_detail_cannot_be_entered_for_line4(self):
        with self.assertRaisesRegex(ValueError, "either the aggregate or printed detail"):
            m1_1065("0", "0", "0", "0", "0", "0", depreciation_book_not_k="1")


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

    def test_negative_line4_adjustment_is_preserved_for_m3_adjusted_assets(self):
        r = m2_1065("1000", "0", "0", "0", "-100", "0", "0", "0")
        self.assertEqual(r["4"], Decimal("-100.00"))
        self.assertEqual(r["5"], Decimal("900.00"))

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


class K1ToPage1TieTests(unittest.TestCase):
    def test_2025_form1065_instructions_source_hash(self):
        source = reference_path("federal", "irs", "2025", "i1065--2025.pdf")
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),
                         "f4a35a24c7abac486908d3610754397a66b2130f0eb425dda897d78a9d91b786")

    def test_box_4c_is_4a_plus_4b(self):
        self.assertEqual(k1_total_guaranteed_payments("1200.00", "300.00"), Decimal("1500.00"))

    def test_box_4c_refuses_blank_not_zeroed(self):
        with self.assertRaises(ValueError):
            k1_total_guaranteed_payments("1200.00", None)

    def test_k1_guaranteed_payments_tie_to_schedule_k_not_form_line10(self):
        self.assertEqual(tie_k1_guaranteed_to_schedule_k("1200.00", "300.00", "1200.00", "300.00"), [])
        diags = tie_k1_guaranteed_to_schedule_k("1400.00", "0.00", "1400.00", "100.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].form, "Schedule K")
        self.assertEqual(diags[0].line, "4a/4b / K-1 boxes 4a/4b")

    def test_guaranteed_payments_negative_refused(self):
        with self.assertRaises(ValueError):
            tie_k1_guaranteed_to_schedule_k("-1.00", "0.00", "0.00", "0.00")

    def test_ordinary_income_ties_to_line23(self):
        self.assertEqual(tie_k1_ordinary_to_line23("-250.00", "-250.00"), [])
        diags = tie_k1_ordinary_to_line23("1000.00", "990.00")
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].line, "23 / K-1 box 1")

    def test_ordinary_income_blank_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            tie_k1_ordinary_to_line23(None, "0.00")

    def test_schedule_k_supported_totals_tie_to_page1(self):
        result = schedule_k_1065(
            line23="1000", box1_total="1000", line10="150", not_line10_guaranteed_payments="50",
            guaranteed_services="150", guaranteed_capital="50",
            partner_k1_guaranteed_payments=[{"partner_id": "P1", "box4a": "100", "box4b": "0"},
                                            {"partner_id": "P2", "box4a": "50", "box4b": "50"}],
            supported_items={"2": "300", "5": "25", "9a": "40", "12": "10"},
        )
        self.assertEqual(result["1"], Decimal("1000.00"))
        self.assertEqual(result["4c"], Decimal("200.00"))
        self.assertEqual(result["2"], Decimal("300.00"))
        self.assertEqual(result["12"], Decimal("10.00"))

    def test_schedule_k_page1_mismatches_and_unbuilt_lines_refused(self):
        args = dict(line23="100", box1_total="99", line10="0", not_line10_guaranteed_payments="0",
                    guaranteed_services="0", guaranteed_capital="0",
                    partner_k1_guaranteed_payments=[], supported_items={})
        with self.assertRaisesRegex(ValueError, "line 1"):
            schedule_k_1065(**args)
        args.update(box1_total="100", supported_items={"13e": "10"})
        with self.assertRaisesRegex(ValueError, "not supported"):
            schedule_k_1065(**args)

    def test_schedule_k_and_k1_guaranteed_payment_tie_is_required(self):
        with self.assertRaisesRegex(ValueError, "line 4a/4b totals do not tie"):
            schedule_k_1065(line23="100", box1_total="100", line10="100",
                             not_line10_guaranteed_payments="100",
                             guaranteed_services="150", guaranteed_capital="50",
                             partner_k1_guaranteed_payments=[{"partner_id": "P1", "box4a": "150", "box4b": "40"}],
                             supported_items={})

    def test_capitalized_guaranteed_payments_are_not_forced_into_line10(self):
        result = schedule_k_1065(
            line23="100", box1_total="100", line10="100", not_line10_guaranteed_payments="50",
            guaranteed_services="100", guaranteed_capital="50",
            partner_k1_guaranteed_payments=[{"partner_id": "P1", "box4a": "100", "box4b": "50"}],
            supported_items={},
        )
        self.assertEqual(result["4c"], Decimal("150.00"))
        self.assertEqual(result["line10_guaranteed_payments"], Decimal("100.00"))
        self.assertEqual(result["not_line10_guaranteed_payments"], Decimal("50.00"))

    def test_item_l_rollforward_and_reported_ending(self):
        result = k1_item_l_capital(
            beginning="1000", contributions="200", current_year_income_loss="300",
            other_increase_decrease="-50", withdrawals_distributions="100", ending="1350",
        )
        self.assertEqual(result["ending"], Decimal("1350.00"))
        self.assertEqual(result["ending_difference"], Decimal("0.00"))
        self.assertTrue(result["balanced"])

    def test_item_l_allows_negative_tax_basis_capital(self):
        result = k1_item_l_capital(
            beginning="0", contributions="0", current_year_income_loss="-500",
            other_increase_decrease="0", withdrawals_distributions="0",
        )
        self.assertEqual(result["ending"], Decimal("-500.00"))

    def test_item_l_requires_reported_ending_to_match_when_printing(self):
        item_l = {
            "beginning": "1000", "contributions": "200", "current_year_income_loss": "300",
            "other_increase_decrease": "-50", "withdrawals_distributions": "100", "ending": "1400",
        }
        with self.assertRaisesRegex(ValueError, "does not match"):
            build_k1_print({"1": "10"}, item_l=item_l)

    def test_item_l_print_builder_emits_all_six_captions(self):
        item_l = {
            "beginning": "1000", "contributions": "200", "current_year_income_loss": "300",
            "other_increase_decrease": "-50", "withdrawals_distributions": "100", "ending": "1350",
        }
        model = build_k1_print({}, item_l=item_l)
        self.assertEqual([row.box for row in model.rows], [
            "L.beginning", "L.contributions", "L.current_year_income_loss",
            "L.other_increase_decrease", "L.withdrawals_distributions", "L.ending",
        ])
        self.assertEqual(model.rows[-1].caption, K1_ITEM_L_CAPTIONS["ending"])


class ScheduleK1PrintTests(unittest.TestCase):
    def test_captions_are_the_printed_2025_box_captions(self):
        self.assertEqual(K1_BOX_CAPTIONS["1"], "Ordinary business income (loss)")
        self.assertEqual(K1_BOX_CAPTIONS["4c"], "Total guaranteed payments")
        self.assertEqual(K1_BOX_CAPTIONS["9c"], "Unrecaptured section 1250 gain")
        self.assertEqual(K1_BOX_CAPTIONS["10"], "Net section 1231 gain (loss)")

    def test_rows_follow_form_order_with_caption_and_amount(self):
        model = build_k1_print({"2": "0", "1": "-1250.5", "4a": "200.00", "4b": "100.00"})
        self.assertEqual([r.box for r in model.rows], ["1", "2", "4a", "4b", "4c"])
        self.assertEqual(model.rows[0].caption, "Ordinary business income (loss)")
        self.assertEqual(str(model.rows[0].amount), "-1250.50")
        self.assertEqual(str(model.rows[-1].amount), "300.00")

    def test_box4c_supplied_total_must_match_4a_and_4b(self):
        with self.assertRaisesRegex(ValueError, "4c must equal"):
            build_k1_print({"4a": "200.00", "4b": "100.00", "4c": "299.99"})

    def test_box4c_without_both_components_refused(self):
        for amounts in ({"4c": "300.00"}, {"4a": "200.00", "4c": "200.00"}):
            with self.subTest(amounts=amounts), self.assertRaisesRegex(ValueError, "requires boxes"):
                build_k1_print(amounts)

    def test_box4c_components_required_amounts_and_nonnegative(self):
        for amounts in ({"4a": None, "4b": "0"}, {"4a": "1", "4b": "-1"}):
            with self.subTest(amounts=amounts), self.assertRaises(ValueError):
                build_k1_print(amounts)

    def test_unbuilt_box_refused(self):
        for box in ("11", "13", "14", "15", "16", "17", "18", "19", "20", "22", "23"):
            with self.assertRaises(ValueError, msg=box):
                build_k1_print({box: "1.00"})

    def test_box_21_prints_as_an_amount(self):
        # Box 21 (foreign taxes paid or accrued) is a plain amount on the 2025 K-1.
        rows = build_k1_print({"21": "50.01"}).rows
        self.assertEqual([(r.box, str(r.amount)) for r in rows], [("21", "50.01")])

    def test_unknown_box_refused(self):
        with self.assertRaises(ValueError):
            build_k1_print({"99": "1.00"})

    def test_blank_amount_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            build_k1_print({"1": None})

    def test_built_boxes_all_have_captions(self):
        self.assertTrue(K1_BUILT_BOXES)
        for box in K1_BUILT_BOXES:
            self.assertIn(box, K1_BOX_CAPTIONS)


if __name__ == "__main__":
    unittest.main()
