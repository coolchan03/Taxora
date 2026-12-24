"""Mississippi 2025 Form 80-105 lines 21-22 (consumer use tax, catastrophe savings tax). Synthetic inputs only.

Hand-checked against the pinned 2025 Form 80-100 instructions (Line 21 and Line 22) and the Form 80-105 lines 21-23.
"""
import os
import unittest
from decimal import Decimal
from unittest import mock

from taxora import release_scope
from taxora.state_ms import MSRefused, prepare_resident_2025
from taxora.state_ms_use_catastrophe import (
    catastrophe_savings_tax_2025, consumer_use_tax_2025, validate_line_result,
)


class StateSwitchGateTests(unittest.TestCase):
    def test_refused_with_switch_off(self):
        with mock.patch.dict(os.environ, {"TAXORA_STATES": ""}):
            with self.assertRaisesRegex(ValueError, "MS state workpaper is not active"):
                consumer_use_tax_2025(untaxed_out_of_state_purchases="100.00", reviewed=True)
            with self.assertRaisesRegex(ValueError, "MS state workpaper is not active"):
                catastrophe_savings_tax_2025(nonqualified_distribution="100.00",
                                             homestead_residence_owned=True,
                                             distribution_on_or_after_age_70=False, reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "requires TAXORA_STATES=1")
class ConsumerUseTaxTests(unittest.TestCase):
    def test_seven_percent_of_untaxed_purchases(self):
        out = consumer_use_tax_2025(untaxed_out_of_state_purchases="1000.00", reviewed=True)
        self.assertEqual(out["tax"], "70.00")  # 1,000 x 7%
        out = consumer_use_tax_2025(untaxed_out_of_state_purchases=Decimal("1234.56"), reviewed=True)
        self.assertEqual(out["tax"], "86.42")  # 86.4192 rounds to 86.42
        self.assertEqual(consumer_use_tax_2025(untaxed_out_of_state_purchases="0", reviewed=True)["tax"], "0.00")

    def test_half_cent_rounds_up(self):
        # 0.50 x 7% = 0.035 exactly; ROUND_HALF_UP gives 0.04.
        self.assertEqual(consumer_use_tax_2025(untaxed_out_of_state_purchases="0.50", reviewed=True)["tax"], "0.04")

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "must be reviewed"):
            consumer_use_tax_2025(untaxed_out_of_state_purchases="100.00")
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            consumer_use_tax_2025(untaxed_out_of_state_purchases="-1.00", reviewed=True)
        with self.assertRaisesRegex(ValueError, "not a float"):
            consumer_use_tax_2025(untaxed_out_of_state_purchases=100.0, reviewed=True)
        with self.assertRaisesRegex(ValueError, "two cents digits"):
            consumer_use_tax_2025(untaxed_out_of_state_purchases="100.005", reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "requires TAXORA_STATES=1")
class CatastropheSavingsTaxTests(unittest.TestCase):
    def test_two_and_one_half_percent_when_no_exemption(self):
        # Owns a qualifying homestead and distribution is before age 70: 2,000 x 2.5% = 50.00.
        out = catastrophe_savings_tax_2025(nonqualified_distribution="2000.00", homestead_residence_owned=True,
                                           distribution_on_or_after_age_70=False, reviewed=True)
        self.assertEqual(out["tax"], "50.00")
        self.assertFalse(out["exempt"])

    def test_either_exemption_makes_tax_zero(self):
        no_homestead = catastrophe_savings_tax_2025(nonqualified_distribution="2000.00",
                                                    homestead_residence_owned=False,
                                                    distribution_on_or_after_age_70=False, reviewed=True)
        age_70 = catastrophe_savings_tax_2025(nonqualified_distribution="2000.00",
                                              homestead_residence_owned=True,
                                              distribution_on_or_after_age_70=True, reviewed=True)
        self.assertEqual((no_homestead["tax"], no_homestead["exempt"]), ("0.00", True))
        self.assertEqual((age_70["tax"], age_70["exempt"]), ("0.00", True))

    def test_half_cent_rounds_up(self):
        # 0.20 x 2.5% = 0.005 exactly; ROUND_HALF_UP gives 0.01.
        out = catastrophe_savings_tax_2025(nonqualified_distribution="0.20", homestead_residence_owned=True,
                                           distribution_on_or_after_age_70=False, reviewed=True)
        self.assertEqual(out["tax"], "0.01")

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "must be reviewed"):
            catastrophe_savings_tax_2025(nonqualified_distribution="10.00", homestead_residence_owned=True,
                                         distribution_on_or_after_age_70=False)
        with self.assertRaisesRegex(ValueError, "homestead flag must be an explicit"):
            catastrophe_savings_tax_2025(nonqualified_distribution="10.00", homestead_residence_owned=None,
                                         distribution_on_or_after_age_70=False, reviewed=True)
        with self.assertRaisesRegex(ValueError, "age-70 flag must be an explicit"):
            catastrophe_savings_tax_2025(nonqualified_distribution="10.00", homestead_residence_owned=True,
                                         distribution_on_or_after_age_70=0, reviewed=True)
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            catastrophe_savings_tax_2025(nonqualified_distribution="-10.00", homestead_residence_owned=True,
                                         distribution_on_or_after_age_70=False, reviewed=True)


@unittest.skipUnless(release_scope.states_active(), "requires TAXORA_STATES=1")
class Form80105Line21To23Tests(unittest.TestCase):
    def test_use_and_catastrophe_tax_flow_into_line_23_and_balance(self):
        # Single, AGI 50,000: line 17 = 1,395 (see test_state_ms single-status case).
        # Line 21 = 70.00, line 22 = 50.00, line 23 = 1,515.00; withholding 1,300 leaves a balance of 215.00.
        use = consumer_use_tax_2025(untaxed_out_of_state_purchases="1000.00", reviewed=True)
        cat = catastrophe_savings_tax_2025(nonqualified_distribution="2000.00", homestead_residence_owned=True,
                                           distribution_on_or_after_age_70=False, reviewed=True)
        result = prepare_resident_2025(
            filing_status="single", adjusted_gross_income=Decimal("50000"), dependents=0,
            withholding=Decimal("1300"), consumer_use_tax=use, catastrophe_savings_tax=cat,
        )
        lines = result["lines"]
        self.assertEqual(lines["17"], "1395.00")
        self.assertEqual(lines["21"], "70.00")
        self.assertEqual(lines["22"], "50.00")
        self.assertEqual(lines["23"], "1515.00")
        self.assertEqual(lines["28"], "1300.00")
        self.assertEqual(lines["35"], "215.00")
        self.assertEqual(lines["37"], "215.00")

    def test_without_lines_21_and_22_totals_are_unchanged(self):
        result = prepare_resident_2025(filing_status="single", adjusted_gross_income=Decimal("50000"), dependents=0)
        self.assertEqual(result["lines"]["21"], "0.00")
        self.assertEqual(result["lines"]["22"], "0.00")
        self.assertEqual(result["lines"]["23"], "1395.00")

    def test_unreviewed_or_foreign_line_results_refused(self):
        use = consumer_use_tax_2025(untaxed_out_of_state_purchases="1000.00", reviewed=True)
        with self.assertRaisesRegex(ValueError, "reviewed line 22 calculation"):
            prepare_resident_2025(filing_status="single", adjusted_gross_income=Decimal("50000"),
                                  dependents=0, catastrophe_savings_tax=use)
        with self.assertRaisesRegex(ValueError, "reviewed line 21 calculation"):
            prepare_resident_2025(filing_status="single", adjusted_gross_income=Decimal("50000"),
                                  dependents=0, consumer_use_tax={"tax": "70.00", "tax_year": 2025})
        with self.assertRaises(ValueError):
            validate_line_result({"tax": "70.00"}, "21")


if __name__ == "__main__":
    unittest.main()
