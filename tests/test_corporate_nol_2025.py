"""2025 corporate NOL deduction with pre-2018 / post-2017 split (queue item 74). Synthetic amounts only.

Source: references/federal/irs/2025/i1120--2025.pdf, SHA-256
49476a6f69a38a0fdb96fea1d66ddc936404e9b2eebb249da8e20830b0743358, line 29a
(80% of taxable income determined without any NOL, section 199A or section
250 deduction, over the pre-2018 carryover; the pre-2018 portion cannot exceed
current taxable income (IRC section 172(a)(2)).
"""
import unittest
from decimal import Decimal

from taxora.corporate_nol_roll import nol_deduction_2025


class Nol2025Tests(unittest.TestCase):
    def test_eighty_percent_limit_on_post2017_only(self):
        out = nol_deduction_2025(taxable_income_without_nol_199a_250="10000", pre2018_carryover="0",
                                 post2017_carryover="20000")
        self.assertEqual(out["limit_80pct"], Decimal("8000.00"))
        self.assertEqual(out["deduction"], Decimal("8000.00"))
        self.assertEqual(out["post2017_carryover_out"], Decimal("12000.00"))

    def test_pre2018_carryover_is_taken_before_the_limit(self):
        out = nol_deduction_2025(taxable_income_without_nol_199a_250="10000", pre2018_carryover="4000",
                                 post2017_carryover="20000")
        self.assertEqual(out["limit_80pct"], Decimal("4800.00"))   # 80% of (10000 - 4000)
        self.assertEqual(out["deduction"], Decimal("8800.00"))      # 4000 + 4800

    def test_pre2018_carryover_cannot_exceed_taxable_income(self):
        out = nol_deduction_2025(taxable_income_without_nol_199a_250="50000",
                                 pre2018_carryover="100000", post2017_carryover="20000")
        self.assertEqual(out["pre2018_used"], Decimal("50000.00"))
        self.assertEqual(out["post2017_used"], Decimal("0.00"))
        self.assertEqual(out["deduction"], Decimal("50000.00"))
        self.assertEqual(out["pre2018_carryover_out"], Decimal("50000.00"))

    def test_negative_base_gives_zero_post_deduction(self):
        out = nol_deduction_2025(taxable_income_without_nol_199a_250="-500", pre2018_carryover="0",
                                 post2017_carryover="100")
        self.assertEqual(out["deduction"], Decimal("0.00"))

    def test_negative_input_refused(self):
        with self.assertRaises(ValueError):
            nol_deduction_2025(taxable_income_without_nol_199a_250="1", pre2018_carryover="-1",
                               post2017_carryover="0")


if __name__ == "__main__":
    unittest.main()


from taxora.corporate_nol_roll import corporate_nol_base_2025  # noqa: E402


class CorporateBaseTests(unittest.TestCase):
    def test_base_is_line28_before_nol_and_special_deductions(self):
        self.assertEqual(corporate_nol_base_2025(line28_taxable_income_before_nol_and_special="12345.67"),
                         Decimal("12345.67"))

    def test_section250_is_not_subtracted_again(self):
        self.assertEqual(corporate_nol_base_2025(line28_taxable_income_before_nol_and_special="1000",
                                                 schedule_c_line22_250="300"), Decimal("1000.00"))

    def test_nonzero_199a_refused(self):
        with self.assertRaises(ValueError):
            corporate_nol_base_2025(line28_taxable_income_before_nol_and_special="1000", line199a="5")
