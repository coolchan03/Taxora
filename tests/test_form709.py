import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form709 import compute, review_record


TAX_REVIEW = {
    "prior_taxable_gifts": "0.00",
    "prior_period_credit": "0.00",
    "specific_exemption_adjustment": "0.00",
    "dsue_amount": "0.00",
    "restored_exclusion_amount": "0.00",
    "foreign_gift_tax_credit": "0.00",
    "extension_payments": "0.00",
}


class Form709Tests(unittest.TestCase):
    def test_review_record(self):
        result = review_record({"tax_year": 2025, "gifts": {"child": "20000.00"},
                                "gift_splitting": False, "future_interest": False,
                                "gst_allocations": None})
        self.assertEqual(result["total_taxable_gifts_after_exclusion"], Decimal("1000.00"))

    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({"tax_year": 2025, "gifts": {"child": "1"},
                           "gift_splitting": False, "future_interest": False,
                           "gst_allocations": None, "extra": True})

    def test_annual_exclusion_is_applied_per_donee(self):
        result = compute(tax_year=2025, gifts={"child-a": "19000", "child-b": "20000"})
        self.assertEqual(result["total_gifts"], Decimal("39000.00"))
        self.assertEqual(result["total_taxable_gifts_after_exclusion"], Decimal("1000.00"))
        self.assertEqual(result["donees"][1]["taxable_gift"], Decimal("1000.00"))

    def test_future_interest_gifts_do_not_receive_the_annual_exclusion(self):
        result = compute(tax_year=2025, gifts={"trust": "20000.00"},
                         future_interest=True)
        self.assertEqual(result["annual_exclusion"], Decimal("0.00"))
        self.assertEqual(result["donees"][0]["annual_exclusion"], Decimal("0.00"))
        self.assertEqual(result["donees"][0]["taxable_gift"], Decimal("20000.00"))
        self.assertTrue(result["future_interest"])

    def test_future_interest_gst_transfer_cannot_claim_an_annual_exclusion(self):
        gst_review = {
            "prior_exemption_used": "0.00", "all_direct_skips_reviewed": True,
            "automatic_indirect_allocations": "0.00", "other_transfer_allocations": "0.00",
            "other_allocations_reviewed": True, "transfers": [{
                "item_number": 1, "donee": "trust", "value": "40000.00",
                "nontaxable_portion": "19000.00", "exemption_allocated": "0.00",
                "direct_skip_confirmed": True,
            }],
        }
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gifts={"trust": "40000.00"}, future_interest=True,
                    gst_allocations=gst_review)
        self.assertEqual(ctx.exception.diagnostic.line, "Schedule D Part 1")

    def test_gift_splitting_applies_one_half_before_each_donee_exclusion(self):
        result = compute(
            tax_year=2025,
            gifts={"Morgan": "23000.00", "Avery": "40000.00"},
            spouse_gifts={"Jo": "20000.00"},
            gift_splitting=True,
            gift_splitting_review={
                "eligibility_confirmed": True,
                "spousal_consent_obtained": True,
                "all_calendar_year_gifts_included": True,
            },
            tax_review=TAX_REVIEW,
        )
        by_donee = {row["donee"]: row for row in result["donees"]}
        self.assertEqual(by_donee["Morgan"]["split_gift"], Decimal("11500.00"))
        self.assertEqual(by_donee["Morgan"]["taxable_gift"], Decimal("0.00"))
        self.assertEqual(by_donee["Avery"]["split_gift"], Decimal("20000.00"))
        self.assertEqual(by_donee["Avery"]["taxable_gift"], Decimal("1000.00"))
        self.assertEqual(by_donee["Jo"]["taxable_gift"], Decimal("0.00"))
        self.assertEqual(result["total_taxable_gifts_after_exclusion"], Decimal("1000.00"))
        self.assertEqual(result["split_gifts_total"], Decimal("41500.00"))
        self.assertEqual(result["gift_tax"]["1"], Decimal("1000.00"))

    def test_gift_splitting_combines_both_donors_before_per_donee_exclusion(self):
        result = compute(
            tax_year=2025,
            gifts={"Morgan": "23000.00"},
            spouse_gifts={"Morgan": "20000.00"},
            gift_splitting=True,
            gift_splitting_review={
                "eligibility_confirmed": True,
                "spousal_consent_obtained": True,
                "all_calendar_year_gifts_included": True,
            },
        )
        row = result["donees"][0]
        self.assertEqual(row["combined_gift"], Decimal("43000.00"))
        self.assertEqual(row["split_gift"], Decimal("21500.00"))
        self.assertEqual(row["taxable_gift"], Decimal("2500.00"))

    def test_gift_splitting_refuses_incomplete_or_negative_review(self):
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gifts={"Avery": "23000.00"},
                    gift_splitting=True, spouse_gifts={})
        review = {"eligibility_confirmed": True,
                  "spousal_consent_obtained": False,
                  "all_calendar_year_gifts_included": True}
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gifts={"Avery": "23000.00"},
                    spouse_gifts={}, gift_splitting=True,
                    gift_splitting_review=review)

    def test_review_record_accepts_reviewed_gift_splitting(self):
        record = {
            "tax_year": 2025, "gifts": {"Morgan": "23000.00"},
            "spouse_gifts": {"Jo": "20000.00"}, "gift_splitting": True,
            "gift_splitting_review": {
                "eligibility_confirmed": True,
                "spousal_consent_obtained": True,
                "all_calendar_year_gifts_included": True,
            },
            "future_interest": False, "gst_allocations": None,
        }
        result = review_record(record)
        self.assertEqual(result["total_taxable_gifts_after_exclusion"], Decimal("0.00"))

    def test_small_gift_is_fully_excluded(self):
        result = compute(tax_year=2025, gifts={"friend": "100"})
        self.assertEqual(result["donees"][0]["annual_exclusion"], Decimal("100.00"))
        self.assertEqual(result["donees"][0]["taxable_gift"], Decimal("0.00"))

    def test_unsupported_paths_are_structured(self):
        cases = (
            {"tax_year": 2024, "gifts": {"a": "1"}},
            {"tax_year": 2025, "gifts": {"a": "1"}, "gift_splitting": True},
            {"tax_year": 2025, "gifts": {"a": "1"}, "gst_allocations": {"a": "1"}},
        )
        for kwargs in cases:
            with self.assertRaises(DiagnosticError) as ctx:
                compute(**kwargs)
            self.assertEqual(ctx.exception.diagnostic.form, "Form 709")

    def test_invalid_gift_input_is_blocked(self):
        for gifts in ({}, {"": "1"}, {"a": "-1"}):
            with self.assertRaises(DiagnosticError):
                compute(tax_year=2025, gifts=gifts)

    def test_non_string_gift_amount_is_a_structured_refusal(self):
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gifts={"child": 1.25})
        self.assertEqual(ctx.exception.diagnostic.line, "gift to child")

    def test_first_period_gift_tax_uses_2025_unified_credit(self):
        result = compute(tax_year=2025, gifts={"child": "15000000.00"},
                         tax_review=TAX_REVIEW)
        tax = result["gift_tax"]
        self.assertEqual(tax["1"], Decimal("14981000.00"))
        self.assertEqual(tax["7"], Decimal("5541800.00"))
        self.assertEqual(tax["19"], Decimal("396400.00"))

    def test_review_record_accepts_explicit_tax_review(self):
        record = {"tax_year": 2025, "gifts": {"child": "15000000.00"},
                  "gift_splitting": False, "future_interest": False,
                  "gst_allocations": None, "tax_review": TAX_REVIEW}
        self.assertEqual(review_record(record)["gift_tax"]["19"], Decimal("396400.00"))

    def test_direct_skip_gst_tax_uses_reviewed_exemption_and_inclusion_ratio(self):
        gst_allocations = {
            "prior_exemption_used": "0.00",
            "all_direct_skips_reviewed": True,
            "automatic_indirect_allocations": "0.00",
            "other_transfer_allocations": "0.00",
            "other_allocations_reviewed": True,
            "transfers": [{
                "item_number": 1, "donee": "grandchild", "value": "40000.00",
                "nontaxable_portion": "19000.00", "exemption_allocated": "10000.00",
                "direct_skip_confirmed": True,
            }],
        }
        result = compute(tax_year=2025, gifts={"grandchild": "40000.00"},
                         gst_allocations=gst_allocations, tax_review=TAX_REVIEW)
        transfer = result["gst"]["part3"][0]
        self.assertEqual(transfer["net_transfer"], Decimal("21000.00"))
        self.assertEqual(transfer["exemption_ratio"], Decimal("0.476"))
        self.assertEqual(transfer["inclusion_ratio"], Decimal("0.524"))
        self.assertEqual(transfer["applicable_rate"], Decimal("0.2096"))
        self.assertEqual(result["gst"]["total_gst_tax"], Decimal("4401.60"))
        self.assertEqual(result["gift_tax"]["16"], Decimal("4401.60"))
        self.assertEqual(result["gift_tax"]["1"], Decimal("25401.60"))

    def test_direct_skip_gst_full_exemption_leaves_no_tax_or_exemption(self):
        gst_review = {
            "prior_exemption_used": "13969000.00",
            "all_direct_skips_reviewed": True,
            "automatic_indirect_allocations": "0.00",
            "other_transfer_allocations": "0.00",
            "other_allocations_reviewed": True,
            "transfers": [{
                "item_number": 1, "donee": "grandchild", "value": "40000.00",
                "nontaxable_portion": "19000.00", "exemption_allocated": "21000.00",
                "direct_skip_confirmed": True,
            }],
        }
        result = compute(tax_year=2025, gifts={"grandchild": "40000.00"},
                         gst_allocations=gst_review)
        self.assertEqual(result["gst"]["part3"][0]["inclusion_ratio"], Decimal("0.000"))
        self.assertEqual(result["gst"]["total_gst_tax"], Decimal("0.00"))
        self.assertEqual(result["gst"]["part2"]["8"], Decimal("0.00"))

    def test_schedule_d_reconciles_reviewed_indirect_and_other_allocations(self):
        gst_review = {
            "prior_exemption_used": "0.00",
            "all_direct_skips_reviewed": True,
            "automatic_indirect_allocations": "500.00",
            "other_transfer_allocations": "200.00",
            "other_allocations_reviewed": True,
            "transfers": [{
                "item_number": 1, "donee": "grandchild", "value": "40000.00",
                "nontaxable_portion": "19000.00", "exemption_allocated": "10000.00",
                "direct_skip_confirmed": True,
            }],
        }
        result = compute(tax_year=2025, gifts={"grandchild": "40000.00"},
                         gst_allocations=gst_review)
        self.assertEqual(result["gst"]["part2"]["5"], Decimal("500.00"))
        self.assertEqual(result["gst"]["part2"]["6"], Decimal("200.00"))
        self.assertEqual(result["gst"]["part2"]["7"], Decimal("10700.00"))
        self.assertEqual(result["gst"]["part2"]["8"], Decimal("13979300.00"))

    def test_schedule_d_calculates_automatic_allocation_for_a_new_indirect_skip_trust(self):
        review = {
            "prior_exemption_used": "0.00", "all_direct_skips_reviewed": True,
            "all_indirect_skips_reviewed": True,
            "other_transfer_allocations": "0.00", "other_allocations_reviewed": True,
            "transfers": [], "indirect_skip_transfers": [{
                "trust_id": "grandchild-trust", "donee": "grandchild",
                "gift_date": "2025-06-01", "taxable_transfer_value": "81000.00",
                "automatic_allocation_applies": True,
                "new_trust_balance_confirmed_zero": True,
                "not_subject_to_etip_confirmed": True,
            }],
        }
        result = compute(tax_year=2025, gifts={"grandchild": "100000.00"},
                         gst_allocations=review)
        self.assertEqual(result["gst"]["part2"]["5"], Decimal("81000.00"))
        allocation = result["gst"]["indirect_skip_allocations"][0]
        self.assertEqual(allocation["exemption_allocated"], Decimal("81000.00"))
        self.assertEqual(allocation["uncovered_transfer_value"], Decimal("0.00"))

    def test_schedule_d_refuses_indirect_skip_auto_allocation_without_new_trust_basis(self):
        review = {
            "prior_exemption_used": "0.00", "all_direct_skips_reviewed": True,
            "all_indirect_skips_reviewed": True,
            "other_transfer_allocations": "0.00", "other_allocations_reviewed": True,
            "transfers": [], "indirect_skip_transfers": [{
                "trust_id": "grandchild-trust", "donee": "grandchild",
                "gift_date": "2025-06-01", "taxable_transfer_value": "81000.00",
                "automatic_allocation_applies": True,
                "new_trust_balance_confirmed_zero": False,
                "not_subject_to_etip_confirmed": True,
            }],
        }
        with self.assertRaises(DiagnosticError) as ctx:
            compute(tax_year=2025, gifts={"grandchild": "100000.00"},
                    gst_allocations=review)
        self.assertEqual(ctx.exception.diagnostic.line, "Schedule D indirect skip 1")

    def test_schedule_d_caps_automatic_allocation_at_remaining_exemption(self):
        review = {
            "prior_exemption_used": "13940000.00", "all_direct_skips_reviewed": True,
            "all_indirect_skips_reviewed": True,
            "other_transfer_allocations": "0.00", "other_allocations_reviewed": True,
            "transfers": [], "indirect_skip_transfers": [{
                "trust_id": "grandchild-trust", "donee": "grandchild",
                "gift_date": "2025-06-01", "taxable_transfer_value": "81000.00",
                "automatic_allocation_applies": True,
                "new_trust_balance_confirmed_zero": True,
                "not_subject_to_etip_confirmed": True,
            }],
        }
        result = compute(tax_year=2025, gifts={"grandchild": "100000.00"},
                         gst_allocations=review)
        self.assertEqual(result["gst"]["part2"]["5"], Decimal("50000.00"))
        self.assertEqual(result["gst"]["indirect_skip_allocations"][0]["uncovered_transfer_value"],
                         Decimal("31000.00"))
        self.assertEqual(result["gst"]["part2"]["8"], Decimal("0.00"))

    def test_schedule_d_computes_zero_when_indirect_trust_is_not_automatically_allocable(self):
        review = {
            "prior_exemption_used": "0.00", "all_direct_skips_reviewed": True,
            "all_indirect_skips_reviewed": True,
            "other_transfer_allocations": "0.00", "other_allocations_reviewed": True,
            "transfers": [], "indirect_skip_transfers": [{
                "trust_id": "grandchild-trust", "donee": "grandchild",
                "gift_date": "2025-06-01", "taxable_transfer_value": "81000.00",
                "automatic_allocation_applies": False,
                "new_trust_balance_confirmed_zero": False,
                "not_subject_to_etip_confirmed": True,
            }],
        }
        result = compute(tax_year=2025, gifts={"grandchild": "100000.00"},
                         gst_allocations=review)
        self.assertEqual(result["gst"]["part2"]["5"], Decimal("0.00"))
        self.assertEqual(result["gst"]["indirect_skip_allocations"][0]["exemption_allocated"],
                         Decimal("0.00"))

    def test_direct_skip_gst_rejects_overallocation_and_gift_mismatch(self):
        base = {
            "prior_exemption_used": "13989000.00",
            "all_direct_skips_reviewed": True,
            "automatic_indirect_allocations": "0.00",
            "other_transfer_allocations": "0.00",
            "other_allocations_reviewed": True,
            "transfers": [{
                "item_number": 1, "donee": "grandchild", "value": "40000.00",
                "nontaxable_portion": "19000.00", "exemption_allocated": "2000.00",
                "direct_skip_confirmed": True,
            }],
        }
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gifts={"grandchild": "40000.00"},
                    gst_allocations=base)
        mismatch = {"prior_exemption_used": "0.00",
                    "all_direct_skips_reviewed": True,
                    "automatic_indirect_allocations": "0.00",
                    "other_transfer_allocations": "0.00",
                    "other_allocations_reviewed": True,
                    "transfers": [dict(base["transfers"][0], exemption_allocated="1000.00")]}
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gifts={"grandchild": "20000.00"},
                    gst_allocations=mismatch)

    def test_cumulative_gift_tax_reconciles_reviewed_prior_gifts_and_credit(self):
        tax_review = dict(TAX_REVIEW, prior_taxable_gifts="1000000.00",
                          prior_period_credit="5500000.00")
        result = compute(tax_year=2025, gifts={"child": "2000000.00"},
                         tax_review=tax_review)
        tax = result["gift_tax"]
        self.assertEqual(tax["3"], Decimal("2981000.00"))
        self.assertEqual(tax["4"], Decimal("1138200.00"))
        self.assertEqual(tax["5"], Decimal("345800.00"))
        self.assertEqual(tax["6"], Decimal("792400.00"))
        self.assertEqual(tax["9"], Decimal("41800.00"))
        self.assertEqual(tax["19"], Decimal("750600.00"))

    def test_prior_period_credit_cannot_exceed_unified_credit(self):
        tax_review = dict(TAX_REVIEW, prior_period_credit="5541800.01")
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gifts={"child": "20000.00"},
                    tax_review=tax_review)

    def test_pre_1977_specific_exemption_reduces_available_credit(self):
        tax_review = dict(TAX_REVIEW, specific_exemption_adjustment="1000.00")
        result = compute(tax_year=2025, gifts={"child": "15000000.00"},
                         tax_review=tax_review)
        self.assertEqual(result["gift_tax"]["11"], Decimal("5540800.00"))
        self.assertEqual(result["gift_tax"]["19"], Decimal("397400.00"))

    def test_pre_1977_specific_exemption_adjustment_is_capped(self):
        tax_review = dict(TAX_REVIEW, specific_exemption_adjustment="6000.01")
        with self.assertRaises(DiagnosticError):
            compute(tax_year=2025, gifts={"child": "20000.00"},
                    tax_review=tax_review)
