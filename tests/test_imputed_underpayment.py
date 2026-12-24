"""Imputed underpayment, 26 CFR 301.6225-1(h) examples (40 percent rate as the examples assume)."""
import unittest

from taxora.imputed_underpayment import SCOPE, SCOPE_MOD, calculate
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


def run_mod(adjs, mods, rate="40", year=2019):
    q = {"reviewed_year": year, "highest_rate_percent": rate, "adjustments": adjs, "modifications": mods,
         "scope": dict.fromkeys(SCOPE_MOD, True), "source_id": "ws-aar", "reviewed": True}
    return calculate(q, digest(q))


def mod(pid, kind, amount, sub="ordinary", grouping="residual"):
    return {"partner_id": pid, "kind": kind, "grouping": grouping, "subgroup": sub, "amount": amount}


class ModificationTests(unittest.TestCase):
    """26 CFR 301.6225-2(f) examples ($100 adjustment, 40 percent)."""

    def setUp(self):
        self.adjs = [adj("a", "residual", "ordinary", "100.00")]

    def test_example_2_amended_return(self):
        out = run_mod(self.adjs, [mod("D", "amended_return", "20.00")])
        self.assertEqual((out["netted_adjustment_at_highest_rate"], out["imputed_underpayment"]), ("80.00", "32.00"))

    def test_examples_3_4_and_6_tax_exempt(self):
        self.assertEqual(run_mod(self.adjs, [mod("C", "tax_exempt", "25.00")])["imputed_underpayment"], "30.00")
        self.assertEqual(run_mod(self.adjs, [mod("C", "tax_exempt", "15.00")])["imputed_underpayment"], "34.00")
        out = run_mod(self.adjs, [mod("C", "tax_exempt", "25.00"), mod("D", "amended_return", "25.00")])
        self.assertEqual(out["imputed_underpayment"], "20.00")

    def test_rate_modification(self):
        adjs = [adj("a", "residual", "ordinary", "1000.00"), adj("b", "residual", "ltcg", "500.00")]
        out = run_mod(adjs, [mod("K", "rate_c_corporation", "250.00"),
                             mod("I", "rate_individual_capital_gain_or_qualified_dividend", "200.00", sub="ltcg")],
                      rate="37", year=2024)
        # (1500 - 450) x 37% + 250 x 21% + 200 x 20% = 388.50 + 52.50 + 40.00
        self.assertEqual(out["imputed_underpayment"], "481.00")

    def test_refusals(self):
        adjs = self.adjs + [adj("b", "residual", "deduction", "-10.00")]
        cases = [
            ([mod("C", "tax_exempt", "100.01")], "exceed"),
            ([mod("C", "tax_exempt", "10.00", sub="deduction")], "net positive"),
            ([mod("C", "other", "10.00")], "kind"),
            ([mod("C", "tax_exempt", "0.00")], "more than zero"),
            ([], "leave the modifications key out"),
        ]
        for mods, msg in cases:
            with self.subTest(msg=msg), self.assertRaisesRegex(WorkpaperError, msg):
                run_mod(adjs, mods)
        with self.assertRaisesRegex(WorkpaperError, "below the highest"):
            run_mod(self.adjs, [mod("K", "rate_c_corporation", "10.00")], rate="20")


if __name__ == "__main__":
    unittest.main()


class OtherModificationTests(unittest.TestCase):
    """26 CFR 301.6225-2(d)(5), (7), (8) and (9) under (b)(2) and (b)(3), eCFR text current as of 2025-12-01.
    A $100 ordinary income adjustment at 40 percent (IU 40.00), as in the (f) examples; synthetic amounts."""

    def test_exclusions(self):
        # Each takes its approved amount out of the total netted partnership adjustment: (100 - 20) x 40% = 32.
        for kind in ("specified_passive_activity_loss", "qie_deficiency_dividend", "closing_agreement",
                     "treaty_exemption"):
            out = run_mod([adj("a", "residual", "ordinary", "100.00")], [mod("X", kind, "20.00")])
            self.assertEqual(out["imputed_underpayment"], "32.00", kind)

    def test_treaty_rate(self):
        # $25 at a 15% treaty rate and $75 at 40%: 30.00 + 3.75 = 33.75 (301.6225-2(b)(3)(ii)-(iii)).
        m = dict(mod("F", "treaty_rate", "25.00"), rate_percent="15")
        out = run_mod([adj("a", "residual", "ordinary", "100.00")], [m])
        self.assertEqual(out["imputed_underpayment"], "33.75")
        with self.assertRaises(WorkpaperError):    # a rate modification needs its approved rate
            run_mod([adj("a", "residual", "ordinary", "100.00")], [mod("F", "treaty_rate", "25.00")])
        with self.assertRaises(WorkpaperError):    # (d)(10) other modifications aren't built
            run_mod([adj("a", "residual", "ordinary", "100.00")], [mod("F", "other", "25.00")])
