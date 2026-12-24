"""Schedule M-2 (Form 1120-S, 2025) columns (a) and (d) derived from Schedule K.

Hand-checked against the Schedule M-2 Worksheet example in the 2025 Instructions for
Form 1120-S (i1120s--2025.pdf pp. 50-51) and IRS ATS test scenario 5 (Great Atomic
Pyrotechnics & Design, Inc., ty25-f1120s-ats-scenario05-08012025.pdf, IRS test data).
"""
import unittest
from decimal import Decimal

from taxora.form1120s_m2_derive import K_LINES, SCOPE, derive

D = Decimal


def base(**k):
    lines = dict.fromkeys(K_LINES, "0")
    lines.update(k)
    return {
        "scope": dict.fromkeys(SCOPE, True),
        "schedule_k": lines,
        "page1_line23c": "0",
        "beginning": {"a": "0", "b": "0", "c": "0", "d": "0"},
        "tax_exempt_related_expenses": "0",
        "other_adjustments": [],
    }


def column(result, col):
    return {k: v for k, v in result["lines"][col].items()}


class InstructionsExample(unittest.TestCase):
    """i1120s 2025 p. 51: no PTEP or AE&P, zero opening balances."""

    def setUp(self):
        q = base(**{"1": "10000", "2": "-3000", "4": "4000", "5a": "16000", "12a": "24000",
                    "12e": "3000", "16a": "5000", "16c": "6000", "16d": "65000"})
        self.r = derive(q)

    def test_aaa_column(self):
        a = column(self.r, "a")
        self.assertEqual(a, {"1": D("0"), "2": D("10000"), "3": D("20000"), "4": D("0"),
                             "5": D("36000"), "6": D("-6000"), "7": D("0"), "8": D("-6000")})
        self.assertEqual(self.r["net_negative_adjustment"], D("6000"))

    def test_other_adjustments_account(self):
        d = column(self.r, "d")
        self.assertEqual((d["3"], d["6"], d["7"], d["8"]), (D("5000"), D("5000"), D("5000"), D("0")))
        # "The remaining $60,000 of distributions aren't entered on Schedule M-2."
        self.assertEqual(self.r["distributions_not_on_m2"], D("60000"))

    def test_statements_itemize_lines_3_and_5(self):
        self.assertEqual([a for _, a in self.r["statements"]["a3"]], [D("4000"), D("16000")])
        self.assertEqual([a for _, a in self.r["statements"]["a5"]],
                         [D("3000"), D("24000"), D("3000"), D("6000")])

    def test_columns_b_and_c_zero(self):
        for col in "bc":
            self.assertTrue(all(v == 0 for v in self.r["lines"][col].values()))


class AtsScenario5(unittest.TestCase):
    """IRS ATS scenario 5. Its line 3 statement lists rental income of 3,625 where its own
    Schedule K line 2 shows 3,575 (KNOWN_ISSUES.md), so line 3 here is 50 lower."""

    def setUp(self):
        q = base(**{"1": "87920", "2": "3575", "11": "11463", "16a": "486", "16c": "486",
                    "16d": "35987"})
        q["beginning"]["a"] = "30238"
        q["other_adjustments"] = [{"column": "a", "line": "3", "reviewed": True, "amount": "2800",
                                   "description": "Gain on Sale Sec 179 Assets"}]
        self.r = derive(q)

    def test_aaa(self):
        a = column(self.r, "a")
        self.assertEqual((a["1"], a["2"], a["4"]), (D("30238"), D("87920"), D("0")))
        self.assertEqual(a["3"], D("6375"))          # scenario prints 6,425 (3,625 + 2,800)
        self.assertEqual(a["5"], D("11949"))         # 11,463 + 486, as printed
        self.assertEqual(a["7"], D("35987"))         # as printed
        self.assertEqual(a["6"], D("112584"))        # scenario 112,634, 50 higher
        self.assertEqual(a["8"], D("76597"))         # scenario 76,647, 50 higher

    def test_oaa_matches_scenario(self):
        d = column(self.r, "d")
        self.assertEqual((d["3"], d["6"], d["7"], d["8"]), (D("486"), D("486"), D("0"), D("486")))
        self.assertEqual(self.r["distributions_not_on_m2"], D("0"))


class DistributionLimits(unittest.TestCase):
    def test_distributions_above_aaa(self):
        q = base(**{"1": "5000", "16a": "2000", "16d": "10000"})
        q["beginning"]["a"] = "1000"
        r = derive(q)
        self.assertEqual((r["lines"]["a"]["7"], r["lines"]["a"]["8"]), (D("6000"), D("0")))
        self.assertEqual((r["lines"]["d"]["7"], r["lines"]["d"]["8"]), (D("2000"), D("0")))
        self.assertEqual(r["distributions_not_on_m2"], D("2000"))

    def test_net_negative_adjustment_after_distributions(self):
        # 10,000 opening; loss 4,000 and 1,000 charity give a 5,000 net negative adjustment,
        # so distributions are limited by the 10,000 AAA, then the adjustment applies.
        q = base(**{"1": "-4000", "12a": "1000", "16d": "3000"})
        q["beginning"]["a"] = "10000"
        r = derive(q)
        a = r["lines"]["a"]
        self.assertEqual((a["2"], a["4"], a["5"], a["6"], a["7"], a["8"]),
                         (D("0"), D("4000"), D("1000"), D("5000"), D("3000"), D("2000")))
        self.assertEqual(r["aaa_before_distributions"], D("10000"))

    def test_negative_aaa_takes_no_distribution(self):
        q = base(**{"1": "1000", "16d": "500"})
        q["beginning"]["a"] = "-2000"
        r = derive(q)
        self.assertEqual((r["lines"]["a"]["7"], r["lines"]["a"]["8"]), (D("0"), D("-1000")))
        self.assertEqual(r["distributions_not_on_m2"], D("500"))

    def test_related_expenses_reduce_oaa_not_aaa(self):
        q = base(**{"1": "1000", "16a": "800", "16c": "300"})
        q["tax_exempt_related_expenses"] = "100"
        r = derive(q)
        self.assertEqual(r["lines"]["a"]["5"], D("200"))
        self.assertEqual((r["lines"]["d"]["3"], r["lines"]["d"]["5"], r["lines"]["d"]["8"]),
                         (D("800"), D("100"), D("700")))


class Refusals(unittest.TestCase):
    def check(self, change, text):
        q = base(**{"1": "1000"})
        change(q)
        with self.assertRaisesRegex(ValueError, text):
            derive(q)

    def test_ptep_or_aep(self):
        self.check(lambda q: q["beginning"].update(c="10"), "columns \\(b\\) and \\(c\\)")

    def test_scope_must_be_attested(self):
        self.check(lambda q: q["scope"].update(no_oil_and_gas_depletion=False), "scope")

    def test_line_23c_tax(self):
        self.check(lambda q: q.update(page1_line23c="50"), "1366")

    def test_related_expenses_above_16c(self):
        self.check(lambda q: q.update(tax_exempt_related_expenses="1"), "can't exceed")

    def test_unreviewed_adjustment(self):
        self.check(lambda q: q["other_adjustments"].append(
            {"column": "a", "line": "3", "reviewed": False, "amount": "5", "description": "x"}), "reviewed")

    def test_negative_distribution(self):
        self.check(lambda q: q["schedule_k"].update({"16d": "-5"}), "positive")

    def test_missing_line(self):
        self.check(lambda q: q["schedule_k"].pop("16f"), "needs Schedule K lines")


if __name__ == "__main__":
    unittest.main()


def with_ep(beginning, aep_first=False, forego_ptep=False, deemed=False, **k):
    q = base(**k)
    q["scope"][SCOPE[0]] = False
    q["beginning"] = beginning
    q["accumulated_earnings"] = {"aep_first": aep_first, "forego_ptep": forego_ptep, "deemed_dividend": deemed}
    return q


class AccumulatedEarnings(unittest.TestCase):
    """2025 i1120s p. 51, Distributions: AAA, then PTEP, then AE&P, then OAA; the elections."""

    B = {"a": "10000", "b": "0", "c": "30000", "d": "0"}

    def test_general_rule_aaa_then_aep(self):
        r = derive(with_ep(self.B, **{"1": "50000", "16d": "70000"}))
        # AAA before distributions 60,000 takes 60,000; the other 10,000 is an AE&P dividend.
        self.assertEqual((r["lines"]["a"]["7"], r["lines"]["c"]["7"], r["lines"]["c"]["8"]),
                         (D("60000"), D("10000"), D("20000")))
        self.assertEqual(r["dividends_from_aep"], D("10000"))
        self.assertEqual(r["distributions_not_on_m2"], D("0"))

    def test_election_to_distribute_aep_first(self):
        r = derive(with_ep(self.B, aep_first=True, **{"1": "50000", "16d": "70000"}))
        self.assertEqual((r["lines"]["c"]["7"], r["lines"]["a"]["7"], r["lines"]["a"]["8"]),
                         (D("30000"), D("40000"), D("20000")))

    def test_ptep_and_the_election_to_forego_it(self):
        b = dict(self.B, b="5000")
        r = derive(with_ep(b, **{"1": "50000", "16d": "65000"}))
        self.assertEqual((r["lines"]["b"]["7"], r["lines"]["c"]["7"]), (D("5000"), D("0")))
        r = derive(with_ep(b, forego_ptep=True, **{"1": "50000", "16d": "65000"}))
        self.assertEqual((r["lines"]["b"]["7"], r["lines"]["c"]["7"]), (D("0"), D("5000")))

    def test_then_oaa_then_off_the_schedule(self):
        r = derive(with_ep(self.B, **{"1": "50000", "16a": "2000", "16d": "100000"}))
        self.assertEqual([r["lines"][c]["7"] for c in "acd"], [D("60000"), D("30000"), D("2000")])
        self.assertEqual(r["distributions_not_on_m2"], D("8000"))

    def test_refusals(self):
        q = with_ep(self.B, **{"16d": "1"})
        q["scope"][SCOPE[0]] = True
        with self.assertRaises(ValueError):
            derive(q)
        with self.assertRaises(ValueError):
            derive(with_ep(self.B, deemed=True, **{"16d": "1"}))
        with self.assertRaises(ValueError):
            derive(with_ep(dict(self.B, c="-1"), **{"16d": "1"}))
