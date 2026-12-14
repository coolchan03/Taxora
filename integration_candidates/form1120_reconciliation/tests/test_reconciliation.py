import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reconciliation import (Amount, Adjustment, BalanceSheet, Difference,
    InputError, L_FIELDS, M_FIELDS, M1Mode, ReconciliationInput, reconcile)


def money(dollars):
    return Amount(dollars * 100, "synthetic-source")


def balance(values, total_assets, total_le):
    return BalanceSheet({k: money(values.get(k, 0)) for k in L_FIELDS},
                        money(total_assets), money(total_le))


def adjustment(id_, dollars, kind):
    return Adjustment(id_, money(dollars), kind)


def fixture():
    # Opening: 100,000 + 30,000 - 5,000 = 125,000; 25,000 + 100,000.
    opening = balance({"1": 100000, "10a": 30000, "10b": 5000,
                       "16": 25000, "25": 100000}, 125000, 125000)
    # Closing: 150,000 + 40,000 - 10,000 = 180,000; 30,000 + 150,000.
    closing = balance({"1": 150000, "10a": 40000, "10b": 10000,
                       "16": 30000, "25": 150000}, 180000, 180000)
    entries = {line: () for line in M_FIELDS}
    entries.update({"2": (adjustment("federal-tax", 7000, Difference.PERMANENT),),
                    "5a": (adjustment("book-dep", 12000, Difference.TEMPORARY),),
                    "5c": (adjustment("meals", 2000, Difference.PERMANENT),),
                    "7interest": (adjustment("interest", 1000, Difference.PERMANENT),),
                    "8a": (adjustment("tax-dep", 20000, Difference.TEMPORARY),)})
    # 100,000 + 7,000 + 12,000 + 2,000 - 1,000 - 20,000 = 100,000.
    return ReconciliationInput(2025, "1120", "synthetic-book", "reviewed-scope",
        M1Mode.STANDALONE, opening, closing, money(100000), entries,
        money(100000), money(180000), money(1000))


def codes(result):
    return {issue.code for issue in result.issues}


class TestReconciliation(unittest.TestCase):
    def test_independently_calculated_example(self):
        r = reconcile(fixture())
        self.assertTrue(r.reconciled)
        self.assertEqual(r.opening_lines["15"], 12500000)
        self.assertEqual(r.closing_lines["15"], 18000000)
        self.assertEqual(r.closing_lines["28"], 18000000)
        self.assertEqual(r.m1_lines["5"], 1400000)
        self.assertEqual(r.m1_lines["6"], 12100000)
        self.assertEqual(r.m1_lines["9"], 2100000)
        self.assertEqual(r.m1_lines["10"], 10000000)
        self.assertEqual(r.difference_totals[Difference.PERMANENT], 800000)
        self.assertEqual(r.difference_totals[Difference.TEMPORARY], -800000)

    def test_all_contra_lines_and_stock(self):
        d = fixture()
        # 100 + 80 - 10 + 200 - 30 + 90 - 20 + 40 - 5 = 445.
        # 40 + 100 + 200 + 130 - 25 = 445.
        s = balance({"1": 100, "2a": 80, "2b": 10, "10a": 200, "10b": 30,
                     "11a": 90, "11b": 20, "13a": 40, "13b": 5,
                     "16": 40, "22a": 100, "22b": 200, "25": 130, "27": 25}, 445, 445)
        r = reconcile(replace(d, closing=s, return_item_d=money(445)))
        self.assertTrue(r.reconciled)
        self.assertEqual(r.closing_lines["net_2"], 7000)
        self.assertEqual(r.closing_lines["net_10"], 17000)
        self.assertEqual(r.closing_lines["net_11"], 7000)
        self.assertEqual(r.closing_lines["net_13"], 3500)
        self.assertEqual(r.closing_lines["22"], 30000)

    def test_unbalanced_opening_detected(self):
        d = fixture()
        bad = replace(d.opening, balances={**d.opening.balances, "16": money(24000)})
        r = reconcile(replace(d, opening=bad))
        self.assertFalse(r.reconciled)
        self.assertIn("L_UNBALANCED", codes(r))
        self.assertIn("L_BOOK_EQUITY_MISMATCH", codes(r))
        self.assertEqual(next(i for i in r.issues if i.code == "L_UNBALANCED").difference_cents, 100000)

    def test_balanced_but_wrong_book_totals(self):
        d = fixture()
        bad = balance({"1": 190000, "25": 190000}, 180000, 180000)
        r = reconcile(replace(d, closing=bad))
        self.assertNotIn("L_UNBALANCED", codes(r))
        self.assertIn("L_BOOK_ASSETS_MISMATCH", codes(r))
        self.assertIn("L_BOOK_EQUITY_MISMATCH", codes(r))
        self.assertIn("L_ITEM_D_MISMATCH", codes(r))

    def test_return_discrepancy_no_plug(self):
        d = fixture()
        r = reconcile(replace(d, return_line_28=money(99999)))
        self.assertEqual(r.m1_lines["10"], 10000000)
        self.assertIn("M1_RETURN_MISMATCH", codes(r))

    def test_exempt_interest_crosscheck(self):
        self.assertIn("M1_EXEMPT_INTEREST_MISMATCH", codes(reconcile(
            replace(fixture(), schedule_k_item_9=money(0)))))

    def test_m3_crosscheck(self):
        d = replace(fixture(), mode=M1Mode.WITH_M3_PART_I, m3_part_i_line_11=money(100000))
        self.assertTrue(reconcile(d).reconciled)
        self.assertIn("M1_M3_BOOK_INCOME_MISMATCH", codes(reconcile(
            replace(d, m3_part_i_line_11=money(100001)))))

    def test_m3_missing_or_conflicting_input(self):
        for kw in ({"mode": M1Mode.WITH_M3_PART_I}, {"m3_part_i_line_11": money(0)},
                   {"mode": M1Mode.M3_FULL}, {"mode": M1Mode.NOT_APPLICABLE},
                   {"mode": "standalone_m1"}):
            with self.subTest(kw=kw), self.assertRaises(InputError):
                replace(fixture(), **kw)

    def test_no_other_year_or_entity(self):
        for kw in ({"year": 2024}, {"year": 2026}, {"year": 2009}, {"form": "1120S"},
                   {"year": "2025"}):
            with self.subTest(kw=kw), self.assertRaises(InputError):
                replace(fixture(), **kw)

    def test_missing_l_field_is_not_zero(self):
        d = fixture().opening
        b = dict(d.balances)
        del b["6"]
        with self.assertRaises(InputError):
            replace(d, balances=b)

    def test_unknown_l_field_rejected(self):
        d = fixture().opening
        with self.assertRaises(InputError):
            replace(d, balances={**d.balances, "15": money(0)})

    def test_missing_m_field_is_not_zero(self):
        d = fixture()
        a = dict(d.adjustments)
        del a["5other"]
        with self.assertRaises(InputError):
            replace(d, adjustments=a)

    def test_invalid_money_types(self):
        for value in (True, None, 1.0, "1"):
            with self.subTest(value=value), self.assertRaises(InputError):
                Amount(value, "ref")

    def test_negative_contra_rejected(self):
        s = fixture().opening
        with self.assertRaises(InputError):
            replace(s, balances={**s.balances, "10b": money(-1)})

    def test_negative_equity_and_loss(self):
        d = fixture()
        s = balance({"1": 50, "16": 70, "25": -20}, 50, 50)
        r = reconcile(replace(d, closing=s, return_item_d=money(50),
            book_net_income=money(-200), return_line_28=money(-200)))
        self.assertTrue(r.reconciled)
        self.assertEqual(r.m1_lines["10"], -20000)

    def test_signed_correction_retains_direction(self):
        d = fixture()
        a = {**d.adjustments, "5other": (adjustment("correction", -3, Difference.PERMANENT),)}
        r = reconcile(replace(d, adjustments=a, return_line_28=money(99997)))
        self.assertTrue(r.reconciled)
        self.assertEqual(r.m1_lines["10"], 9999700)

    def test_every_m1_bucket(self):
        d = fixture()
        a = {k: (adjustment(k, i+1, Difference.TEMPORARY),) for i,k in enumerate(M_FIELDS)}
        # 1..7 added, 8..12 subtracted = 28 - 50 = -22.
        r = reconcile(replace(d, adjustments=a, return_line_28=money(99978), schedule_k_item_9=money(8)))
        self.assertTrue(r.reconciled)
        self.assertEqual(r.m1_lines["5"], 22 * 100)
        self.assertEqual(r.m1_lines["8"], 33 * 100)

    def test_exact_cent_arithmetic(self):
        d = fixture()
        a = {**d.adjustments, "4": (Adjustment("fraction", Amount(1, "ref"), Difference.TEMPORARY),)}
        r = reconcile(replace(d, adjustments=a, return_line_28=Amount(10000001, "ref")))
        self.assertTrue(r.reconciled)
        self.assertEqual(r.m1_lines["10"], 10000001)

    def test_duplicate_allocation(self):
        d = fixture()
        with self.assertRaises(InputError):
            replace(d, adjustments={**d.adjustments, "4": d.adjustments["2"]})

    def test_unclassified_nonzero_blocks(self):
        d = fixture()
        a = {**d.adjustments, "4": (adjustment("unknown", 1, Difference.REVIEW),)}
        r = reconcile(replace(d, adjustments=a, return_line_28=money(100001)))
        self.assertFalse(r.reconciled)
        self.assertIn("M1_UNCLASSIFIED_DIFFERENCE", codes(r))

    def test_statement_hints(self):
        d = fixture()
        s = balance({"6": 100, "18": 80, "26": 20}, 100, 100)
        r = reconcile(replace(d, closing=s, return_item_d=money(100)))
        self.assertEqual(r.required_l_statements, ("6", "18", "26"))

    def test_snapshots_are_immutable(self):
        d = fixture()
        r = reconcile(d)
        for mapping in (d.opening.balances, d.adjustments, r.m1_lines, r.closing_lines):
            with self.assertRaises(TypeError):
                mapping["1"] = 1

    def test_no_blank_source(self):
        with self.assertRaises(InputError):
            Amount(1, "  ")
        with self.assertRaises(InputError):
            replace(fixture(), applicability_ref="")

    def test_null_is_not_explicit_zero(self):
        d = fixture()
        with self.assertRaises(InputError):
            replace(d, adjustments={**d.adjustments, "4": None})
        with self.assertRaises(InputError):
            replace(d, return_line_28=None)

    def test_diagnostic_does_not_echo_unknown_key(self):
        d = fixture()
        with self.assertRaises(InputError) as e:
            replace(d, adjustments={**d.adjustments, "private-example": ()})
        self.assertNotIn("private-example", str(e.exception))


if __name__ == "__main__":
    unittest.main()
