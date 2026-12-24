import os
import unittest
from decimal import Decimal
from unittest import mock

from taxora.state_tx_franchise import (
    TxFranchiseError,
    total_revenue,
    no_tax_due_check,
    tx_franchise_status,
    compute_tx_franchise_tax,
    NO_TAX_DUE_THRESHOLD_2025,
    EZ_REVENUE_LIMIT_2025,
    COMP_CAP_PER_PERSON_2025,
    compute_tx_credit_claims,
    FORM_05_160_SOURCE,
    compute_tx_item28,
    compute_tx_item17,
    FORM_05_914_SOURCE,
)


class TxTotalRevenueTests(unittest.TestCase):
    def test_sums_revenue_lines(self):
        self.assertEqual(total_revenue([Decimal("100000"), Decimal("250000.50")]), Decimal("350000.50"))

    def test_empty_is_zero(self):
        self.assertEqual(total_revenue([]), Decimal("0"))

    def test_negative_line_refused(self):
        with self.assertRaises(TxFranchiseError):
            total_revenue([Decimal("100"), Decimal("-1")])


class TxNoTaxDueTests(unittest.TestCase):
    def test_threshold_pinned_to_official_2025_value(self):
        self.assertEqual(NO_TAX_DUE_THRESHOLD_2025, Decimal("2470000"))

    def test_at_threshold_is_no_tax_due(self):
        self.assertTrue(no_tax_due_check(Decimal("2470000")))

    def test_below_threshold_is_no_tax_due(self):
        self.assertTrue(no_tax_due_check(Decimal("100")))

    def test_above_threshold_is_taxable(self):
        self.assertFalse(no_tax_due_check(Decimal("2470000.01")))

    def test_negative_revenue_refused(self):
        with self.assertRaises(TxFranchiseError):
            no_tax_due_check(Decimal("-5"))


class TxStatusTests(unittest.TestCase):
    def test_below_threshold_status(self):
        s = tx_franchise_status(Decimal("1000000"))
        self.assertEqual(s["taxable_entity"], False)
        self.assertEqual(s["no_tax_due"], True)
        self.assertEqual(s["state_status"], "unsupported")
        self.assertEqual(s["jurisdiction"], "TX")

    def test_above_threshold_is_taxable_entity(self):
        s = tx_franchise_status(Decimal("3000000"))
        self.assertEqual(s["taxable_entity"], True)
        self.assertEqual(s["no_tax_due"], False)

    def test_ez_limit_pinned_to_official_2025_value(self):
        self.assertEqual(EZ_REVENUE_LIMIT_2025, Decimal("20000000"))
        self.assertTrue(tx_franchise_status(Decimal("3000000"))["ez_eligible"])
        self.assertFalse(tx_franchise_status(Decimal("20000001"))["ez_eligible"])


def _calc(**overrides):
    args = dict(
        total_revenue=Decimal("3000000"),
        tx_gross_receipts=Decimal("3000000"),
        everywhere_gross_receipts=Decimal("3000000"),
    )
    args.update(overrides)
    return compute_tx_franchise_tax(**args)


class TxNoTaxDueComputeTests(unittest.TestCase):
    def test_no_tax_due_entity_returns_zero(self):
        result = _calc(total_revenue=Decimal("1000000"))
        self.assertEqual(result["tax"], Decimal("0"))
        self.assertEqual(result["reason"], "no_tax_due")


class TxMarginTaxTests(unittest.TestCase):
    # Revenue 3,000,000: 70% = 2,100,000; revenue less $1M = 2,000,000 (lowest, no COGS/comp).
    def test_standard_rate_on_lowest_margin(self):
        result = _calc()
        self.assertEqual(result["margin"], Decimal("2000000.00"))
        self.assertEqual(result["tax"], Decimal("15000.00"))  # 2,000,000 x 0.75%
        self.assertEqual(result["rate"], Decimal("0.0075"))

    def test_retail_wholesale_rate(self):
        result = _calc(rate_class="retail_wholesale")
        self.assertEqual(result["tax"], Decimal("7500.00"))  # 2,000,000 x 0.375%

    def test_seventy_percent_is_lowest_when_revenue_is_large(self):
        result = _calc(total_revenue=Decimal("5000000"), tx_gross_receipts=Decimal("5000000"),
                       everywhere_gross_receipts=Decimal("5000000"))
        self.assertEqual(result["margin"], Decimal("3500000.00"))  # 70% of 5,000,000
        self.assertEqual(result["tax"], Decimal("26250.00"))

    def test_cogs_deduction_used_when_lowest(self):
        result = _calc(cogs=Decimal("2500000"))  # revenue less COGS = 500,000
        self.assertEqual(result["margin"], Decimal("500000.00"))
        self.assertEqual(result["tax"], Decimal("3750.00"))

    def test_compensation_deduction_capped_at_450000_per_person(self):
        # Uncapped, revenue less compensation would be 1,500,000; capped it is 2,550,000,
        # so the lowest margin is the $1 million deduction at 2,000,000.
        result = _calc(compensation_by_person={"officer": Decimal("1500000")})
        self.assertEqual(result["margin"], Decimal("2000000.00"))

    def test_compensation_below_cap_used_when_lowest(self):
        result = _calc(total_revenue=Decimal("5000000"), tx_gross_receipts=Decimal("5000000"),
                       everywhere_gross_receipts=Decimal("5000000"),
                       compensation_by_person={"a": Decimal("400000"), "b": Decimal("600000")})
        # a: 400,000; b capped at 450,000 -> total 850,000; revenue less = 4,150,000; 70% = 3,500,000 lower
        self.assertEqual(result["margin"], Decimal("3500000.00"))
        result = _calc(total_revenue=Decimal("3000000"), tx_gross_receipts=Decimal("3000000"),
                       everywhere_gross_receipts=Decimal("3000000"),
                       compensation_by_person={"a": Decimal("2000000")})
        self.assertEqual(result["margin"], Decimal("2000000.00"))  # capped 450,000 -> 2,550,000

    def test_negative_cogs_refused(self):
        with self.assertRaises(TxFranchiseError):
            _calc(cogs=Decimal("-1"))


class TxApportionmentTests(unittest.TestCase):
    def test_half_texas_factor(self):
        result = _calc(tx_gross_receipts=Decimal("1500000"))
        self.assertEqual(result["apportionment_factor"], Decimal("0.5000"))
        self.assertEqual(result["tax"], Decimal("7500.00"))  # 1,000,000 x 0.75%

    def test_factor_rounded_to_four_places(self):
        result = _calc(total_revenue=Decimal("3000000"), tx_gross_receipts=Decimal("1"),
                       everywhere_gross_receipts=Decimal("3"))
        self.assertEqual(result["apportionment_factor"], Decimal("0.3333"))
        self.assertEqual(result["tax"], Decimal("4999.50"))  # 2,000,000 x 0.3333 x 0.75%

    def test_texas_greater_than_everywhere_is_one(self):
        result = _calc(tx_gross_receipts=Decimal("3100000"))
        self.assertEqual(result["apportionment_factor"], Decimal("1.0000"))

    def test_zero_texas_receipts_is_zero_tax(self):
        result = _calc(tx_gross_receipts=Decimal("0"))
        self.assertEqual(result["apportionment_factor"], Decimal("0.0000"))
        self.assertEqual(result["tax"], Decimal("0.00"))

    def test_missing_receipts_refused(self):
        with self.assertRaises(TxFranchiseError):
            compute_tx_franchise_tax(total_revenue=Decimal("3000000"),
                                     tx_gross_receipts=None,
                                     everywhere_gross_receipts=Decimal("3000000"))

    def test_float_inputs_refused(self):
        with self.assertRaises(TxFranchiseError):
            _calc(total_revenue=3000000.0)


class TxEzComputationTests(unittest.TestCase):
    def test_ez_rate_on_total_revenue_without_margin_deductions(self):
        result = _calc(ez=True)  # revenue 3,000,000 x 0.331%
        self.assertEqual(result["tax"], Decimal("9930.00"))
        self.assertEqual(result["rate"], Decimal("0.00331"))
        self.assertIsNone(result["margin"])

    def test_ez_refused_above_20_million(self):
        with self.assertRaises(TxFranchiseError):
            _calc(ez=True, total_revenue=Decimal("20000001"), tx_gross_receipts=Decimal("20000001"),
                  everywhere_gross_receipts=Decimal("20000001"))

    def test_ez_refused_with_margin_deduction(self):
        with self.assertRaises(TxFranchiseError):
            _calc(ez=True, cogs=Decimal("100"))

    def test_ez_and_retail_rate_cannot_both_apply(self):
        with self.assertRaises(TxFranchiseError):
            _calc(ez=True, rate_class="retail_wholesale")


class TxRateClassTests(unittest.TestCase):
    def test_unknown_rate_class_refused(self):
        with self.assertRaises(TxFranchiseError):
            _calc(rate_class="gaming")


class TxCreditClaimTests(unittest.TestCase):
    def test_credit_limit_and_remaining_tax(self):
        result = compute_tx_credit_claims(
            tax_due_before_credits=Decimal("10000"),
            available={"research": Decimal("7000"), "historic": Decimal("4000")},
            claimed={"research": Decimal("3000"), "historic": Decimal("2000")},
        )
        self.assertEqual(result["credit_limit"], Decimal("5000.00"))
        self.assertEqual(result["total_credits_claimed"], Decimal("5000.00"))
        self.assertEqual(result["tax_after_credits"], Decimal("5000.00"))
        self.assertEqual(result["source_form"], "05-160")

    def test_credit_claims_flow_through_franchise_tax_items31_to33(self):
        result = _calc(credit_available={"research": Decimal("10000")},
                       credit_claimed={"research": Decimal("5000")})
        self.assertEqual(result["tax"], Decimal("15000.00"))
        self.assertEqual(result["total_credits_claimed_item32"], Decimal("5000.00"))
        self.assertEqual(result["tax_after_credits_item33"], Decimal("10000.00"))
        self.assertEqual(result["discount_item34"], Decimal("0.00"))
        self.assertEqual(result["total_tax_due_item35"], Decimal("10000.00"))

    def test_total_claims_cannot_exceed_credit_limit(self):
        with self.assertRaises(TxFranchiseError):
            compute_tx_credit_claims(tax_due_before_credits=Decimal("1000"),
                                     available={"a": Decimal("1000"), "b": Decimal("1000")},
                                     claimed={"a": Decimal("300"), "b": Decimal("300")})

    def test_claim_cannot_exceed_category_balance(self):
        with self.assertRaises(TxFranchiseError):
            compute_tx_credit_claims(tax_due_before_credits=Decimal("1000"),
                                     available={"research": Decimal("400")},
                                     claimed={"research": Decimal("401")})

    def test_claim_cannot_exceed_form_limit_individually(self):
        with self.assertRaises(TxFranchiseError):
            compute_tx_credit_claims(tax_due_before_credits=Decimal("1000"),
                                     available={"research": Decimal("1000")},
                                     claimed={"research": Decimal("501")})

    def test_unknown_claim_category_and_float_refused(self):
        with self.assertRaises(TxFranchiseError):
            compute_tx_credit_claims(tax_due_before_credits=Decimal("1000"),
                                     available={}, claimed={"other": Decimal("1")})
        with self.assertRaises(TxFranchiseError):
            compute_tx_credit_claims(tax_due_before_credits=Decimal("1000"),
                                     available={"research": 5.0}, claimed={"research": Decimal("1")})

    def test_source_pin_is_2025_official_credit_schedule(self):
        self.assertEqual(FORM_05_160_SOURCE[0], "references/state-local/US-TX/2025/05-160-f-25.pdf")
        self.assertEqual(len(FORM_05_160_SOURCE[1]), 64)


class TxItem28Tests(unittest.TestCase):
    def test_qualifying_deductions_reduce_item29_before_tax(self):
        result = _calc(item28_inputs={
            "solar_amortized_cost": Decimal("200000"), "solar_criteria_met": True,
            "clean_coal_amortized_cost": Decimal("100000"), "clean_coal_criteria_met": True,
            "relocation_costs": Decimal("100000"), "relocation_criteria_met": True,
            "first_annual_report": True,
        })
        self.assertEqual(result["apportioned_margin_item27"], Decimal("2000000.00"))
        self.assertEqual(result["item28_deduction"], Decimal("130000.00"))
        self.assertEqual(result["taxable_margin_item29"], Decimal("1870000.00"))
        self.assertEqual(result["tax"], Decimal("14025.00"))

    def test_item28_cannot_reduce_margin_below_zero_and_no_carryover(self):
        result = compute_tx_item28(
            apportioned_margin=Decimal("1000"),
            solar_amortized_cost=Decimal("50000"), solar_criteria_met=True,
        )
        self.assertEqual(result["item28_deduction"], Decimal("1000.00"))
        self.assertEqual(result["taxable_margin_item29"], Decimal("0.00"))
        self.assertEqual(result["disallowed_no_carryover"], Decimal("4000.00"))

    def test_solar_and_clean_coal_require_eligibility_attestation(self):
        for kwargs in ({"solar_amortized_cost": Decimal("1")},
                       {"clean_coal_amortized_cost": Decimal("1")}):
            with self.subTest(kwargs=kwargs), self.assertRaises(TxFranchiseError):
                compute_tx_item28(apportioned_margin=Decimal("100"), **kwargs)

    def test_relocation_requires_eligibility_and_first_annual_report(self):
        with self.assertRaisesRegex(TxFranchiseError, "Section 171.109"):
            compute_tx_item28(apportioned_margin=Decimal("100"),
                              relocation_costs=Decimal("25"))
        with self.assertRaisesRegex(TxFranchiseError, "first annual report"):
            compute_tx_item28(apportioned_margin=Decimal("100"),
                              relocation_costs=Decimal("25"),
                              relocation_criteria_met=True, first_annual_report=False)

    def test_ez_computation_rejects_item28(self):
        with self.assertRaisesRegex(TxFranchiseError, "does not allow Item 28"):
            _calc(ez=True, item28_inputs={"solar_amortized_cost": Decimal("100"),
                                          "solar_criteria_met": True})

    def test_ez_computation_rejects_credits(self):
        with self.assertRaisesRegex(TxFranchiseError, "does not allow franchise tax credits"):
            _calc(ez=True, credit_available={}, credit_claimed={})

    def test_2025_franchise_instruction_source_hash_pin(self):
        self.assertEqual(FORM_05_914_SOURCE[0], "references/state-local/US-TX/2025/05-914.pdf")
        self.assertEqual(FORM_05_914_SOURCE[1], "d0066e19c5b180f22687737796209e80b51bd06c73c375f6f59c2c828a7a7f09")


# Base for Item 17 hand checks: revenue 3,000,000, six people paid 2,650,000 in total (the cap
# applies to none of them), so revenue less compensation = 350,000, the lowest margin option.
# Item 17 then moves compensation and therefore the margin and the tax at 0.75%.
_ITEM17_PEOPLE = {"a": Decimal("450000"), "b": Decimal("450000"), "c": Decimal("450000"),
                  "d": Decimal("450000"), "e": Decimal("450000"), "f": Decimal("400000")}


class TxItem17Tests(unittest.TestCase):
    def test_item17_is_signed_sum_of_three_categories(self):
        self.assertEqual(compute_tx_item17(active_duty=Decimal("20000"), aerospace=Decimal("5000"),
                                           undocumented_worker=Decimal("50000")), Decimal("-25000"))

    def test_no_item17_inputs_gives_zero(self):
        self.assertEqual(compute_tx_item17(), Decimal("0"))

    def test_base_margin_without_item17(self):
        result = _calc(compensation_by_person=_ITEM17_PEOPLE)
        self.assertEqual(result["margin"], Decimal("350000.00"))
        self.assertEqual(result["tax"], Decimal("2625.00"))  # 350,000 x 0.75%

    def test_active_duty_adds_to_compensation_and_lowers_margin(self):
        # Compensation 2,650,000 + 20,000 = 2,670,000; revenue less = 330,000; tax 2,475.00
        result = _calc(compensation_by_person=_ITEM17_PEOPLE,
                       compensation_other={"active_duty": Decimal("20000")})
        self.assertEqual(result["margin"], Decimal("330000.00"))
        self.assertEqual(result["tax"], Decimal("2475.00"))

    def test_undocumented_worker_reduces_compensation_and_raises_margin(self):
        # Compensation 2,650,000 - 50,000 = 2,600,000; revenue less = 400,000; tax 3,000.00
        result = _calc(compensation_by_person=_ITEM17_PEOPLE,
                       compensation_other={"undocumented_worker": Decimal("50000")})
        self.assertEqual(result["margin"], Decimal("400000.00"))
        self.assertEqual(result["tax"], Decimal("3000.00"))

    def test_three_categories_offset_each_other(self):
        # Item 17 = 20,000 + 5,000 - 50,000 = -25,000; compensation 2,625,000; margin 375,000; tax 2,812.50
        result = _calc(compensation_by_person=_ITEM17_PEOPLE,
                       compensation_other={"active_duty": Decimal("20000"), "aerospace": Decimal("5000"),
                                           "undocumented_worker": Decimal("50000")})
        self.assertEqual(result["margin"], Decimal("375000.00"))
        self.assertEqual(result["tax"], Decimal("2812.50"))

    def test_item17_applies_after_apportionment(self):
        # Half Texas receipts: factor 0.5; margin 330,000 x 0.5 = 165,000; tax 1,237.50
        result = _calc(compensation_by_person=_ITEM17_PEOPLE, tx_gross_receipts=Decimal("1500000"),
                       compensation_other={"active_duty": Decimal("20000")})
        self.assertEqual(result["apportionment_factor"], Decimal("0.5000"))
        self.assertEqual(result["apportioned_margin_item27"], Decimal("165000.00"))
        self.assertEqual(result["tax"], Decimal("1237.50"))

    def test_item17_alone_creates_compensation_deduction(self):
        # No per-person pay; active duty 2,000,000 gives revenue less compensation = 1,000,000,
        # which is the lowest option; tax 7,500.00
        result = _calc(compensation_other={"active_duty": Decimal("2000000")})
        self.assertEqual(result["margin"], Decimal("1000000.00"))
        self.assertEqual(result["tax"], Decimal("7500.00"))

    def test_negative_category_amount_refused(self):
        with self.assertRaises(TxFranchiseError):
            compute_tx_item17(undocumented_worker=Decimal("-1"))
        with self.assertRaises(TxFranchiseError):
            _calc(compensation_other={"active_duty": Decimal("-1")})

    def test_unknown_category_and_float_refused(self):
        with self.assertRaises(TxFranchiseError):
            _calc(compensation_other={"bonus": Decimal("1")})
        with self.assertRaises(TxFranchiseError):
            _calc(compensation_other={"active_duty": 1.0})
        with self.assertRaises(TxFranchiseError):
            _calc(compensation_other=[Decimal("1")])

    def test_ez_computation_rejects_item17(self):
        with self.assertRaises(TxFranchiseError):
            _calc(ez=True, compensation_other={"active_duty": Decimal("1")})

    def test_item17_refused_when_states_switch_is_off(self):
        env = dict(os.environ)
        env.pop("TAXORA_STATES", None)
        with mock.patch.dict(os.environ, env, clear=True):
            with self.assertRaises(ValueError) as ctx:
                compute_tx_item17(active_duty=Decimal("1"))
        self.assertIn("TX state workpaper is not active", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
