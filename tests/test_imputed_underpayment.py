"""Imputed underpayment, 26 CFR 301.6225-1(h) examples (40 percent rate as the examples assume)."""
import unittest

from taxora.imputed_underpayment import SCOPE, calculate
from taxora.individual_payroll import WorkpaperError, digest


def adj(aid, grouping, subgroup, amount, kind=None):
    return {"adjustment_id": aid, "grouping": grouping, "subgroup": subgroup, "credit_kind": kind, "amount": amount}


def run(adjs, rate="40", year=2019):
    q = {"reviewed_year": year, "highest_rate_percent": rate, "adjustments": adjs,
         "scope": dict.fromkeys(SCOPE, True), "source_id": "ws-aar", "reviewed": True}
    return calculate(q, digest(q))


def non_iu(out):
    return [s["subgroup"] for s in out["adjustments_not_resulting_in_imputed_underpayment"]]


class ImputedUnderpaymentTests(unittest.TestCase):
    def test_example_1_separate_subgroups(self):
        out = run([adj("a", "residual", "ordinary_income", "5.00"), adj("b", "residual", "ordinary_deduction", "-10.00")])
        self.assertEqual(out["imputed_underpayment"], "2.00")
        self.assertEqual(non_iu(out), ["ordinary_deduction"])

    def test_example_2_same_subgroup_nets_negative(self):
        out = run([adj("a", "residual", "ordinary", "5.00"), adj("b", "residual", "ordinary", "-10.00")])
        self.assertEqual(out["imputed_underpayment"], "0.00")
        self.assertEqual(non_iu(out), ["ordinary"])

    def test_example_3_residual_and_credit(self):
        out = run([adj("a", "residual", "ordinary", "200.00"), adj("b", "residual", "ltcg", "75.00"),
                   adj("c", "residual", "ltcl", "50.00"), adj("d", "residual", "depreciation", "30.00"),
                   adj("e", "credit", "credit", "2.00", "credit")])
        self.assertEqual((out["total_netted_partnership_adjustment"], out["tax_on_netted_adjustment"],
                          out["imputed_underpayment"]), ("355.00", "142.00", "144.00"))

    def test_example_4_recharacterization(self):
        out = run([adj("a", "residual", "ordinary", "125.00"), adj("b", "residual", "ltcg", "-125.00")])
        self.assertEqual(out["imputed_underpayment"], "50.00")
        self.assertEqual(non_iu(out), ["ltcg"])

    def test_examples_8_and_9_creditable_foreign_tax(self):
        self.assertEqual(run([adj("a", "creditable_expenditure", "general", "100.00")])["imputed_underpayment"],
                         "100.00")
        out = run([adj("a", "creditable_expenditure", "general", "-400.00"),
                   adj("b", "creditable_expenditure", "passive", "400.00")])
        self.assertEqual(out["imputed_underpayment"], "400.00")
        self.assertEqual(non_iu(out), ["general"])

    def test_example_12_reallocation(self):
        out = run([adj("a", "reallocation", "A_ordinary", "30.00"), adj("b", "reallocation", "B_ordinary", "-30.00"),
                   adj("c", "reallocation", "B_ltcl", "70.00"), adj("d", "reallocation", "A_ltcl", "-70.00")])
        self.assertEqual(out["imputed_underpayment"], "40.00")
        self.assertEqual(non_iu(out), ["B_ordinary", "A_ltcl"])

    def test_examples_13_and_14_chapter_1_net_negative(self):
        base = [adj("a", "residual", "ordinary", "100.00"),
                adj("t", "credit", "chapter_1", "-25.00", "chapter_1_tax_or_partnership_imputed_underpayment")]
        out = run(base + [adj("c", "credit", "credits", "-20.00", "credit")])
        self.assertEqual((out["imputed_underpayment"], out["chapter_1_net_negative_applied"],
                          out["chapter_1_net_negative_not_taken_into_account"]), ("0.00", "20.00", "5.00"))
        self.assertEqual(non_iu(out), [])
        out = run(base + [adj("c", "credit", "credits", "-50.00", "credit")])
        self.assertEqual((out["imputed_underpayment"], out["chapter_1_net_negative_applied"],
                          out["chapter_1_net_negative_not_taken_into_account"]), ("0.00", "0.00", "25.00"))
        self.assertEqual(sorted(non_iu(out)), ["credits", "ordinary"])

    def test_example_15_and_37_percent(self):
        out = run([adj("a", "residual", "recharacterized", "40.00"), adj("b", "residual", "basis", "30.00"),
                   adj("c", "credit", "1400Z", "4.00", "chapter_1_tax_or_partnership_imputed_underpayment")],
                  year=2022)
        self.assertEqual(out["imputed_underpayment"], "32.00")
        self.assertTrue(any("37 percent" in r for r in out["review"]))
        out = run([adj("a", "residual", "ordinary", "1000.01")], rate="37", year=2025)
        self.assertEqual(out["imputed_underpayment"], "370.00")
        self.assertFalse(any("37 percent" in r for r in out["review"]))

    def test_refusals(self):
        cases = [
            (lambda: run([adj("a", "other", "x", "1.00")]), "Grouping"),
            (lambda: run([adj("a", "credit", "x", "1.00")]), "credit-grouping"),
            (lambda: run([adj("a", "residual", "x", "1.00", "credit")]), "Only credit"),
            (lambda: run([adj("a", "credit", "x", "1.00", "credit"),
                          adj("b", "credit", "x", "1.00", "chapter_1_tax_or_partnership_imputed_underpayment")]),
             "mix"),
            (lambda: run([adj("a", "residual", "x", "1.00"), adj("a", "residual", "y", "1.00")]), "Duplicate"),
            (lambda: run([]), "at least one"),
            (lambda: run([adj("a", "residual", "x", "1.00")], year=2017), "after 2017"),
            (lambda: run([adj("a", "residual", "x", "1.00")], rate="0"), "percent string"),
        ]
        for f, msg in cases:
            with self.subTest(msg=msg), self.assertRaisesRegex(WorkpaperError, msg):
                f()


if __name__ == "__main__":
    unittest.main()
