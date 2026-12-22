"""Form 172 Part I (2025) for estates and trusts, hand-checked against the form lines.

Sources: references/federal/irs/2025/f172--2025.pdf Parts I and II; i172--2025.pdf lines 1-10,
17, 19-22, 23, 24 and the NOL deduction limitation rule.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_nol import (
    form172_part1_estate_trust as nol,
    form172_part2_estate_trust as part2,
    nol_deduction_limit_80 as limit80,
)


class Form172EstateTrustPart1Tests(unittest.TestCase):
    def test_nonbusiness_deduction_excess_is_added_back(self):
        # Line 1: -10,000 + 600 exemption = -9,400. Line 9: 2,000 - 500 = 1,500 added back.
        # Line 24: -9,400 + 1,500 = -7,900 -> NOL 7,900.
        r = nol(taxable_income="-10000", exemption="600",
                nonbusiness_deductions="2000", nonbusiness_income="500")
        self.assertEqual((r["1"], r["9"], r["24"], r["nol"]),
                         (D("-9400"), D("1500"), D("-7900"), D("7900")))

    def test_capital_loss_limited_to_3000_with_carryover_added_back(self):
        # Lines 2/3: 5,500 - 1,000 = line 4 of 4,500. Line 16 Schedule D loss 5,500:
        # line 18 5,500, line 19 3,000 (limit), line 20 2,500, line 21 0.
        # Line 22: 4,500 - 2,500 = 2,000 added back. Line 1: -20,000 + 600 = -19,400.
        # Line 24: -19,400 + 2,000 = -17,400.
        r = nol(taxable_income="-20000", exemption="600",
                nonbusiness_capital_losses="5500", nonbusiness_capital_gains="1000",
                schedule_d_net_loss="5500")
        self.assertEqual((r["4"], r["15"], r["18"], r["19"], r["20"], r["21"], r["22"]),
                         (D("4500"), D("4500"), D("5500"), D("3000"), D("2500"), D("0"), D("2000")))
        self.assertEqual((r["24"], r["nol"]), (D("-17400"), D("17400")))

    def test_section_1202_exclusion_added_back(self):
        # Line 1: -5,000 + 600 = -4,400. Line 17 1,000 added back: -3,400.
        r = nol(taxable_income="-5000", exemption="600", section_1202_exclusion="1000")
        self.assertEqual((r["24"], r["nol"]), (D("-3400"), D("3400")))

    def test_line_10_capped_at_line_5(self):
        # Line 3 3,000 -> line 5 3,000; line 7 0; line 8 3,000; line 6 500:
        # line 9 0; line 10 = 2,500 (below line 5). Line 1 -10,000 -> NOL 10,000.
        r = nol(taxable_income="-10000", nonbusiness_capital_gains="3000",
                nonbusiness_deductions="500")
        self.assertEqual((r["5"], r["8"], r["9"], r["10"]),
                         (D("3000"), D("3000"), D("0"), D("2500")))
        self.assertEqual(r["nol"], D("10000"))

    def test_other_year_nol_is_added_back(self):
        # Line 1 -9,400; line 23 1,000 added back: -8,400.
        r = nol(taxable_income="-10000", exemption="600", nol_from_other_years="1000")
        self.assertEqual((r["23"], r["24"], r["nol"]), (D("1000"), D("-8400"), D("8400")))

    def test_income_year_has_no_nol(self):
        r = nol(taxable_income="10000", exemption="600")
        self.assertEqual((r["1"], r["24"], r["nol"]), (D("10600"), D("10600"), D("0")))

    def test_charitable_and_distribution_deductions_are_added_to_line_1(self):
        # Taxable income -2,000 + charitable 3,000 + IDD 4,000 + exemption 600 = 5,600 (no NOL).
        r = nol(taxable_income="-2000", charitable_deduction="3000",
                income_distribution_deduction="4000", exemption="600")
        self.assertEqual((r["1"], r["nol"]), (D("5600"), D("0")))

    def test_negative_positive_line_is_refused(self):
        with self.assertRaises(ValueError):
            nol(taxable_income="0", nonbusiness_deductions="-1")


if __name__ == "__main__":
    unittest.main()


class Form172Part2AndEightyPercentTests(unittest.TestCase):
    def test_two_columns_carry_line10_into_the_next_column(self):
        # 2nd preceding: line 9 = 10,000 + 2,000 charitable + 600 exemption = 12,600; line 10 = 50,000 - 12,600 = 37,400.
        # 1st preceding: line 1 = 37,400; line 9 = 20,000 + 1,000 + 500 + 200 - 300 + 600 = 22,000; line 10 = 15,400.
        r = part2(nol="50000", columns=[
            {"taxable_income": "10000", "charitable_deduction": "2000", "exemption": "600"},
            {"taxable_income": "20000", "net_capital_loss": "1000", "section_1202_exclusion": "500",
             "agi_adjustment": "200", "itemized_adjustment": "-300", "exemption": "600"},
        ])
        self.assertEqual([c["9"] for c in r["columns"]], [D("12600"), D("22000")])
        self.assertEqual([c["10"] for c in r["columns"]], [D("37400"), D("15400")])
        self.assertEqual(r["columns"][1]["1"], D("37400"))
        self.assertEqual(r["carryover"], D("15400"))

    def test_modified_taxable_income_floors_at_zero_and_keeps_the_nol(self):
        # Line 2 -50,000 + 600 exemption is below zero, so line 9 is 0 and line 10 keeps all 1,000.
        r = part2(nol="1000", columns=[{"taxable_income": "-50000", "exemption": "600"}])
        self.assertEqual((r["columns"][0]["9"], r["columns"][0]["10"], r["carryover"]),
                         (D("0"), D("1000"), D("1000")))

    def test_no_column_carries_the_whole_nol(self):
        self.assertEqual(part2(nol="7900")["carryover"], D("7900"))

    def test_negative_part2_positive_line_is_refused(self):
        with self.assertRaises(ValueError):
            part2(nol="1000", columns=[{"net_capital_loss": "-5"}])

    def test_eighty_percent_limit_on_post_2017_nol_for_2025(self):
        # 80% x 100,000 = 80,000 limit; 80,000 deducted; 20,000 post-2017 NOL carried on.
        r = limit80(tax_year=2025, taxable_income="100000", post_2017_nol="100000")
        self.assertEqual((r["limit"], r["deduction"], r["post_2017_carryover"], r["pre_2018_carryover"]),
                         (D("80000"), D("80000"), D("20000"), D("0")))

    def test_pre_2018_nol_reduces_the_base_for_the_80_percent_rule(self):
        # Base 50,000 - 10,000 = 40,000; 80% = 32,000 > 30,000 post-2017, so all 30,000 is allowed.
        # Limit 10,000 + 30,000 = 40,000 = deduction (below 50,000 taxable income). Nothing carried.
        r = limit80(tax_year=2025, taxable_income="50000", pre_2018_nol="10000", post_2017_nol="30000")
        self.assertEqual((r["limit"], r["deduction"], r["pre_2018_carryover"], r["post_2017_carryover"]),
                         (D("40000"), D("40000"), D("0"), D("0")))

    def test_80_percent_binds_and_pre_2018_is_absorbed_first(self):
        # Base 40,000 - 10,000 = 30,000; 80% = 24,000 of post-2017 allowed. Limit 34,000.
        # Pre-2018 10,000 used first, post-2017 24,000 used; 26,000 post-2017 carried on.
        r = limit80(tax_year=2025, taxable_income="40000", pre_2018_nol="10000", post_2017_nol="50000")
        self.assertEqual((r["limit"], r["deduction"], r["pre_2018_carryover"], r["post_2017_carryover"]),
                         (D("34000"), D("34000"), D("0"), D("26000")))

    def test_deduction_capped_at_taxable_income_keeps_pre_2018_carryover(self):
        # Pre-2018 40,000 but taxable income 30,000: deduct 30,000, carry 10,000 of pre-2018 NOL.
        r = limit80(tax_year=2025, taxable_income="30000", pre_2018_nol="40000")
        self.assertEqual((r["limit"], r["deduction"], r["pre_2018_carryover"]),
                         (D("40000"), D("30000"), D("10000")))

    def test_negative_taxable_income_allows_no_post_2017_deduction(self):
        # 80% of a negative base is zero, so the 10,000 post-2017 NOL carries on unused.
        r = limit80(tax_year=2025, taxable_income="-5000", post_2017_nol="10000")
        self.assertEqual((r["deduction"], r["post_2017_carryover"]), (D("0"), D("10000")))

    def test_80_percent_rule_does_not_apply_before_2021(self):
        r = limit80(tax_year=2019, taxable_income="100000", post_2017_nol="100000")
        self.assertEqual((r["limit"], r["deduction"], r["post_2017_carryover"]),
                         (D("100000"), D("100000"), D("0")))
