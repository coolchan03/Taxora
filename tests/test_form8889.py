"""Form 8889 (2025) hand-checked cases.

Limits from the 2025 Instructions for Form 8889: $4,300 self-only, $8,550 family, $1,000 at 55,
Line 3 Limitation Chart ($4,300 / $5,300 / $8,550 / $9,550 a month, total / 12), line 6 equal
split, Additional Contribution Amount Worksheet ($1,000 x months / 12), line 13 = smaller of
line 2 or line 12, 20% tax on line 16 (Schedule 2 line 17c), 10% tax on line 20 (line 17d).
"""
import unittest

from taxora.form8889 import form8889, form8889_2026
from taxora.individual_payroll import WorkpaperError

SELF12, FAM12 = ["self"] * 12, ["family"] * 12


class Form8889Tests(unittest.TestCase):
    def test_self_only_full_year_with_employer(self):
        r = form8889(months=SELF12, line2="3000", line9_employer="1000")
        l = r["lines"]
        self.assertEqual((l["1"], l["3"], l["8"], l["11"], l["12"], l["13"]),
                         ("self", "4300.00", "4300.00", "1000.00", "3300.00", "3000.00"))
        self.assertEqual(r["line3_rule"], "3")
        self.assertEqual((r["schedule1"]["13"], r["excess_contributions"]), ("3000.00", "0.00"))

    def test_family_over_limit_leaves_excess(self):
        r = form8889(months=FAM12, line2="9000")
        self.assertEqual((r["lines"]["13"], r["excess_contributions"]), ("8550.00", "450.00"))

    def test_unmarried_55_adds_1000_on_line3(self):
        self.assertEqual(form8889(months=SELF12, age_55_or_older=True)["lines"]["3"], "5300.00")
        self.assertEqual(form8889(months=FAM12, age_55_or_older=True)["lines"]["3"], "9550.00")

    def test_changed_coverage_takes_greater_of_chart_or_december(self):
        # Self Jan-Jun, family Jul-Dec: chart (6 x 4,300 + 6 x 8,550) / 12 = 6,425; December 8,550.
        r = form8889(months=["self"] * 6 + ["family"] * 6)
        self.assertEqual((r["lines"]["3"], r["line3_chart"]["limit"], r["line3_rule"]),
                         ("8550.00", "6425.00", "4"))
        # Family Jan-Jun, self Jul-Dec: chart 6,425 beats December's 4,300.
        self.assertEqual(form8889(months=["family"] * 6 + ["self"] * 6)["lines"]["3"], "6425.00")

    def test_not_eligible_in_december_uses_chart(self):
        # Self-only Jan-Apr: 4 x 4,300 = 17,200 / 12 = 1,433.33.
        r = form8889(months=["self"] * 4 + ["none"] * 8, line2="2000")
        self.assertEqual((r["lines"]["3"], r["lines"]["13"], r["line3_rule"]),
                         ("1433.33", "1433.33", "5 (chart)"))

    def test_last_month_rule(self):
        r = form8889(months=["none"] * 11 + ["family"])
        self.assertEqual((r["lines"]["3"], r["line3_rule"]), ("8550.00", "2 (last-month rule)"))

    def test_spouses_split_family_limit_and_line7(self):
        r = form8889(months=FAM12, married=True, age_55_or_older=True,
                     spouse_separate_hsa_family=True, line2="6000")
        l = r["lines"]
        self.assertEqual((l["3"], l["6"], l["7"], l["8"], l["13"]),
                         ("8550.00", "4275.00", "1000.00", "5275.00", "5275.00"))
        agreed = form8889(months=FAM12, married=True, spouse_separate_hsa_family=True,
                          line6_share="8550")
        self.assertEqual(agreed["lines"]["6"], "8550.00")

    def test_married_55_medicare_from_october(self):
        # Chart: 9 x 8,550 / 12 = 6,412.50; line 7: 9 x 1,000 / 12 = 750.
        r = form8889(months=["family"] * 9 + ["medicare"] * 3, married=True, age_55_or_older=True)
        self.assertEqual((r["lines"]["3"], r["lines"]["7"], r["lines"]["8"]),
                         ("6412.50", "750.00", "7162.50"))

    def test_archer_msa_reduces_line5(self):
        self.assertEqual(form8889(months=SELF12, line4_archer_msa="1000")["lines"]["5"], "3300.00")

    def test_excess_employer_contributions(self):
        r = form8889(months=SELF12, line9_employer="5000", line2="100")
        self.assertEqual((r["lines"]["12"], r["lines"]["13"], r["excess_employer_contributions"]),
                         ("0.00", "0.00", "700.00"))

    def test_distributions_and_part3(self):
        r = form8889(months=SELF12, line14a="2000", line15="1500", line18_last_month_rule="1200")
        self.assertEqual((r["lines"]["16"], r["lines"]["17b"], r["lines"]["20"], r["lines"]["21"]),
                         ("500.00", "100.00", "1200.00", "120.00"))
        self.assertEqual(r["schedule1"]["8f"], "1700.00")
        self.assertEqual(r["schedule2"], {"17c": "100.00", "17d": "120.00"})
        excepted = form8889(months=SELF12, line14a="2000", line15="1500", excepted_distributions="500")
        self.assertEqual((excepted["lines"]["17a"], excepted["lines"]["17b"]), (True, "0.00"))

    def test_december_family_coverage_checks_the_family_box(self):
        self.assertEqual(form8889(months=["self"] * 7 + ["family"] * 5)["lines"]["1"], "family")
        self.assertEqual(form8889(months=["self"] * 7 + ["family"] * 4 + ["none"])["lines"]["1"], "self")

    def test_dependent_gets_no_deduction(self):
        self.assertEqual(form8889(months=SELF12, line2="1000", dependent=True)["lines"]["13"], "0.00")

    def test_refusals(self):
        with self.assertRaises(WorkpaperError):
            form8889(months=["self"] * 11)
        with self.assertRaises(WorkpaperError):
            form8889(months=["self"] * 6 + ["family"] * 6, married=True, age_55_or_older=True)
        with self.assertRaises(WorkpaperError):
            form8889(months=SELF12, line14a="100", line14b="200")
        with self.assertRaises(WorkpaperError):
            form8889(months=["family"] * 6 + ["none"] * 6, married=True, spouse_separate_hsa_family=True)


class Form8889_2026Tests(unittest.TestCase):
    """2026 printed form: $4,400 self-only and $8,750 family (line 3); Schedule 2 lines 13c and 13d."""

    def test_self_only_full_year_with_employer(self):
        # Line 3 4,400; line 8 4,400; line 12 = 4,400 - 1,000 = 3,400; line 13 = min(3,000, 3,400).
        r = form8889_2026(months=SELF12, line2="3000", line9_employer="1000")
        l = r["lines"]
        self.assertEqual((l["1"], l["3"], l["8"], l["12"], l["13"]),
                         ("self", "4400.00", "4400.00", "3400.00", "3000.00"))
        self.assertEqual((r["schedule1"]["13"], r["excess_contributions"]), ("3000.00", "0.00"))

    def test_family_over_limit_leaves_excess(self):
        # Line 3 8,750; contribution 9,000 gives line 13 8,750 and 250 excess.
        r = form8889_2026(months=FAM12, line2="9000")
        self.assertEqual((r["lines"]["3"], r["lines"]["13"], r["excess_contributions"]),
                         ("8750.00", "8750.00", "250.00"))

    def test_distributions_and_last_month_rule_use_2026_schedule2_lines(self):
        # Line 14c 1,000 - line 15 400 = line 16 600; 20% = 120.00 (Schedule 2 line 13c).
        # Line 20 = 500 (line 18); 10% = 50.00 (Schedule 2 line 13d). Schedule 1 8f = 600 + 500.
        r = form8889_2026(months=SELF12, line14a="1000", line15="400", line18_last_month_rule="500")
        self.assertEqual((r["lines"]["16"], r["lines"]["17b"], r["lines"]["20"], r["lines"]["21"]),
                         ("600.00", "120.00", "500.00", "50.00"))
        self.assertEqual(r["schedule1"], {"8f": "1100.00", "13": "0.00"})
        self.assertEqual(r["schedule2"], {"13c": "120.00", "13d": "50.00"})
        self.assertNotIn("17c", r["schedule2"])

    def test_dependent_gets_no_deduction(self):
        self.assertEqual(form8889_2026(months=SELF12, line2="1000", dependent=True)["lines"]["13"], "0.00")

    def test_part_year_uses_the_line3_chart(self):
        # Not eligible in December: 4 x 4,400 / 12 = 1,466.67.
        r = form8889_2026(months=["self"] * 4 + ["none"] * 8, line2="4400")
        self.assertEqual((r["lines"]["3"], r["lines"]["13"], r["line3_rule"]), ("1466.67", "1466.67", "5 (chart)"))

    def test_last_month_rule_and_changed_coverage(self):
        r = form8889_2026(months=["none"] * 6 + ["family"] * 6)
        self.assertEqual((r["lines"]["1"], r["lines"]["3"]), ("family", "8750.00"))
        # Family for 8 months, then self-only: (8 x 8,750 + 4 x 4,400) / 12 = 7,300, more than 4,400.
        r = form8889_2026(months=["family"] * 8 + ["self"] * 4)
        self.assertEqual(r["lines"]["3"], "7300.00")

    def test_age_55_amounts(self):
        self.assertEqual(form8889_2026(months=SELF12, age_55_or_older=True)["lines"]["3"], "5400.00")
        self.assertEqual(form8889_2026(months=FAM12, age_55_or_older=True)["lines"]["3"], "9750.00")
        r = form8889_2026(months=FAM12, age_55_or_older=True, married=True)
        self.assertEqual((r["lines"]["3"], r["lines"]["7"], r["lines"]["8"]), ("8750.00", "1000.00", "9750.00"))
        r = form8889_2026(months=["family"] * 9 + ["medicare"] * 3, age_55_or_older=True, married=True)
        self.assertEqual((r["lines"]["3"], r["lines"]["7"]), ("6562.50", "750.00"))

    def test_spouses_split_the_family_limit(self):
        r = form8889_2026(months=FAM12, married=True, spouse_separate_hsa_family=True)
        self.assertEqual(r["lines"]["6"], "4375.00")
        r = form8889_2026(months=FAM12, married=True, spouse_separate_hsa_family=True, line6_share="8000")
        self.assertEqual(r["lines"]["6"], "8000.00")

    def test_says_the_instructions_are_read_but_not_pinned(self):
        self.assertIn("not hash-pinned", form8889_2026(months=SELF12)["source_note"])

    def test_refusals_fail_closed(self):
        with self.assertRaises(WorkpaperError):
            form8889_2026(months=["self"] * 6 + ["family"] * 6, married=True, age_55_or_older=True)
        with self.assertRaises(WorkpaperError):
            form8889_2026(months=["family"] * 6 + ["none"] * 6, married=True, spouse_separate_hsa_family=True)
        with self.assertRaises(WorkpaperError):
            form8889_2026(months=SELF12, line14a="100", line14b="200")
        with self.assertRaises(WorkpaperError):
            form8889_2026(months=SELF12, line2="-1")


if __name__ == "__main__":
    unittest.main()
