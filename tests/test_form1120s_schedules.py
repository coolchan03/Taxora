"""Form 1120-S (2025) Schedule K line 18, Schedule M-1, M-2 and Schedule L tie-outs.

Synthetic amounts only. Captions pinned to IRS f1120s--2025.pdf (local references copy).
"""
import unittest
from decimal import Decimal

from taxora.form1120s_schedules import (
    k_line18,
    schedule_k_1120s,
    tie_k1_ordinary_to_line22,
    m1_reconcile,
    m1_tie_to_k18,
    m2_roll_forward,
    m2_four_columns,
    reconcile_s_corp_income,
    schedule_l_1120s,
    tie_schedule_l_1120s,
)


class ScheduleKLine18Tests(unittest.TestCase):
    def test_line18_is_lines_1_to_10_less_11_to_12e_and_16f(self):
        items = {k: "0.00" for k in ("1", "2", "3a", "3b", "4", "5a", "6", "7", "8a", "9", "10",
                                     "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        items.update({"1": "100000.00", "3a": "500.00", "3b": "100.00",
                      "4": "500.00", "5a": "200.00", "8a": "1000.00",
                      "11": "3000.00", "12a": "700.00", "16f": "50.00"})
        result = schedule_k_1120s(items)
        self.assertEqual(result["3c"], Decimal("400.00"))
        self.assertEqual(result["18"], Decimal("98350.00"))
        self.assertEqual(k_line18(items), Decimal("98350.00"))

    def test_missing_printed_line_is_refused_not_zeroed(self):
        with self.assertRaises(ValueError):
            k_line18({"1": "10.00"})

    def test_invalid_amount_is_refused(self):
        with self.assertRaises(ValueError):
            k_line18({"1": "abc"})

    def test_unknown_key_is_refused(self):
        with self.assertRaises(ValueError):
            k_line18({"99": "1.00"})

    def test_line3c_cannot_be_supplied_instead_of_components(self):
        items = {k: "0" for k in ("1", "2", "4", "5a", "6", "7", "8a", "9", "10",
                                  "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        items["3c"] = "100"
        with self.assertRaisesRegex(ValueError, "not a printed line"):
            k_line18(items)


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

    def test_four_accounts_are_computed_independently(self):
        aaa = m2_roll_forward(beginning="0", ordinary_income="10000", other_additions="20000",
                              loss="0", other_reductions="36000", distributions="0", account="aaa")
        oaa = m2_roll_forward(beginning="0", ordinary_income="0", other_additions="5000",
                              loss="0", other_reductions="0", distributions="5000", account="oaa")
        self.assertEqual(aaa, Decimal("-6000.00"))
        self.assertEqual(oaa, Decimal("0.00"))

    def test_aaa_distributions_limited_to_pre_distribution_balance_before_net_negative_adjustment(self):
        ending = m2_roll_forward(
            beginning="0", ordinary_income="0", other_additions="20000", loss="3000",
            other_reductions="24000", distributions="65000", account="aaa",
            pre_distribution_aaa="0", net_negative_adjustment="6000",
        )
        self.assertEqual(ending, Decimal("-6000.00"))

    def test_unknown_m2_account_refused(self):
        with self.assertRaisesRegex(ValueError, "account"):
            m2_roll_forward(beginning="0", ordinary_income="0", other_additions="0",
                            loss="0", other_reductions="0", distributions="0", account="capital")

    def test_four_column_schedule_matches_2025_irs_worked_example(self):
        zero = {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"}
        result = m2_four_columns(
            aaa={"1": "0", "2": "10000", "3": "20000", "4": "0", "5": "36000", "7": "0"},
            pttep=zero,
            accumulated_earnings_profits=zero,
            oaa={"1": "0", "2": "0", "3": "5000", "4": "0", "5": "0", "7": "5000"},
        )
        self.assertEqual(result["a"]["6"], Decimal("-6000.00"))
        self.assertEqual(result["a"]["8"], Decimal("-6000.00"))
        self.assertEqual(result["b"]["8"], Decimal("0.00"))
        self.assertEqual(result["c"]["8"], Decimal("0.00"))
        self.assertEqual(result["d"]["6"], Decimal("5000.00"))
        self.assertEqual(result["d"]["8"], Decimal("0.00"))

    def test_four_column_schedule_requires_all_four_accounts(self):
        zero = {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"}
        with self.assertRaisesRegex(ValueError, r"column \(c\)"):
            m2_four_columns(aaa=zero, pttep=zero, accumulated_earnings_profits=None, oaa=zero)

    def test_aaa_distribution_order_applies_before_net_negative_adjustment(self):
        zero = {"1": "0", "2": "0", "3": "0", "4": "0", "5": "0", "7": "0"}
        result = m2_four_columns(
            aaa={"1": "0", "2": "10000", "3": "0", "4": "0", "5": "0", "7": "15000"},
            pttep=zero, accumulated_earnings_profits=zero, oaa=zero,
            aaa_pre_distribution_balance="10000", aaa_net_negative_adjustment="5000",
        )
        self.assertEqual(result["a"]["6"], Decimal("10000.00"))
        self.assertEqual(result["a"]["8"], Decimal("-5000.00"))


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

    def test_printed_schedule_l_totals_both_periods_with_contra_accounts(self):
        assets = {line: "0" for line in ("1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9",
                                           "10a", "10b", "11a", "11b", "12", "13a", "13b", "14")}
        liabilities = {line: "0" for line in ("16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26")}
        assets.update({"1": "1000", "2a": "500", "2b": "-50", "10a": "1000", "10b": "-300"})
        liabilities.update({"16": "200", "17": "300", "22": "100", "24": "1550", "26": "-50"})
        result = schedule_l_1120s(beginning=assets | liabilities,
                                  ending=(assets | {"1": "1200"}) | liabilities)
        self.assertEqual(result["beginning"]["15"], Decimal("2150.00"))
        self.assertEqual(result["beginning"]["27"], Decimal("2100.00"))
        self.assertFalse(result["beginning"]["balanced"])
        # A balanced ending period: total assets 2,350; liabilities/equity 2,350.
        ending_assets = assets | {"1": "1200"}
        ending_liabilities = liabilities | {"24": "1800"}
        result = schedule_l_1120s(beginning=assets | liabilities,
                                  ending=ending_assets | ending_liabilities)
        self.assertEqual(result["ending"]["15"], Decimal("2350.00"))
        self.assertEqual(result["ending"]["27"], Decimal("2350.00"))
        self.assertTrue(result["ending"]["balanced"])

    def test_schedule_l_requires_printed_rows_and_negative_contra_values(self):
        empty = {line: "0" for line in ("1", "2a", "2b", "3", "4", "5", "6", "7", "8", "9",
                                         "10a", "10b", "11a", "11b", "12", "13a", "13b", "14",
                                         "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26")}
        with self.assertRaisesRegex(ValueError, "missing line"):
            schedule_l_1120s(beginning={"1": "0"}, ending=empty)
        with self.assertRaisesRegex(ValueError, "contra account"):
            schedule_l_1120s(beginning=empty | {"2b": "5"}, ending=empty)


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

    def test_combined_reconciliation_requires_all_income_ties(self):
        k_items = {k: "0" for k in ("1", "2", "3a", "3b", "4", "5a", "6", "7", "8a", "9", "10",
                                     "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        k_items["1"] = "100"
        m1_inputs = {"net_income_per_books": "100", "income_k_not_books": "0",
                     "expenses_books_not_k": "0", "income_books_not_k": "0",
                     "deductions_k_not_books": "0"}
        result = reconcile_s_corp_income(schedule_k_items=k_items, m1_inputs=m1_inputs,
                                         page1_line22="100", shareholder_k1_box1="100")
        self.assertTrue(result["balanced"])
        self.assertEqual(result["schedule_k"]["18"], Decimal("100.00"))
        self.assertEqual(result["diagnostics"], [])

    def test_combined_reconciliation_reports_both_independent_mismatches(self):
        k_items = {k: "0" for k in ("1", "2", "3a", "3b", "4", "5a", "6", "7", "8a", "9", "10",
                                     "11", "12a", "12b", "12c", "12d", "12e", "16f")}
        k_items["1"] = "100"
        m1_inputs = {"net_income_per_books": "90", "income_k_not_books": "0",
                     "expenses_books_not_k": "0", "income_books_not_k": "0",
                     "deductions_k_not_books": "0"}
        result = reconcile_s_corp_income(schedule_k_items=k_items, m1_inputs=m1_inputs,
                                         page1_line22="100", shareholder_k1_box1="99")
        self.assertFalse(result["balanced"])
        self.assertEqual(len(result["diagnostics"]), 2)
        self.assertEqual({d.line for d in result["diagnostics"]}, {
            "line 4 less line 7 / Schedule K line 18", "22 / K-1 box 1"})
