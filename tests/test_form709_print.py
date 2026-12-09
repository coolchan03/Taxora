import unittest
from decimal import Decimal

from taxora.diagnostics import DiagnosticError
from taxora.form709 import compute
from taxora.form709_print import render


class Form709PrintTests(unittest.TestCase):
    def result(self):
        return {"tax_year": 2025, "annual_exclusion": Decimal("19000.00"),
                "future_interest": False,
                "donees": [{"donee": "child-a", "gift": Decimal("20000.00"),
                            "annual_exclusion": Decimal("19000.00"), "taxable_gift": Decimal("1000.00")}],
                "total_gifts": Decimal("20000.00"),
                "total_taxable_gifts_after_exclusion": Decimal("1000.00")}

    def test_render_includes_draft_banner_and_donee(self):
        text = render(self.result())
        self.assertIn("DRAFT - NOT FOR FILING", text)
        self.assertIn("child-a", text)
        self.assertIn("1,000.00", text)

    def test_render_labels_future_interest_and_shows_no_annual_exclusion(self):
        result = compute(tax_year=2025, gifts={"trust": "20000.00"},
                         future_interest=True)
        text = render(result)
        self.assertIn("Future-interest gifts", text)
        self.assertIn("Annual exclusion per donee: 0.00", text)
        self.assertIn("20,000.00", text)

    def test_render_includes_reviewed_gift_tax_lines(self):
        result = compute(tax_year=2025, gifts={"child": "15000000.00"}, tax_review={
            "prior_taxable_gifts": "0", "prior_period_credit": "0",
            "specific_exemption_adjustment": "0", "dsue_amount": "0",
            "restored_exclusion_amount": "0", "foreign_gift_tax_credit": "0",
            "extension_payments": "0",
        })
        text = render(result)
        self.assertIn("Gift tax due (line 19): 396,400.00", text)
        self.assertIn("Overpayment (line 20a): 0.00", text)

    def test_render_reconciles_and_displays_gift_split_values(self):
        result = compute(
            tax_year=2025, gifts={"child": "23000.00"},
            spouse_gifts={"child": "20000.00"}, gift_splitting=True,
            gift_splitting_review={
                "eligibility_confirmed": True,
                "spousal_consent_obtained": True,
                "all_calendar_year_gifts_included": True,
            },
        )
        text = render(result)
        self.assertIn("Gift splitting", text)
        self.assertIn("21,500.00", text)
        self.assertIn("2,500.00", text)

    def test_render_includes_reviewed_schedule_d_gst_summary(self):
        tax_review = {
            "prior_taxable_gifts": "0.00", "prior_period_credit": "0.00",
            "specific_exemption_adjustment": "0.00", "dsue_amount": "0.00",
            "restored_exclusion_amount": "0.00", "foreign_gift_tax_credit": "0.00",
            "extension_payments": "0.00",
        }
        result = compute(
            tax_year=2025, gifts={"grandchild": "40000.00"},
            gst_allocations={"prior_exemption_used": "0.00",
                "all_direct_skips_reviewed": True,
                "automatic_indirect_allocations": "0.00",
                "other_transfer_allocations": "0.00",
                "other_allocations_reviewed": True, "transfers": [{
                    "item_number": 1, "donee": "grandchild", "value": "40000.00",
                    "nontaxable_portion": "19000.00", "exemption_allocated": "10000.00",
                    "direct_skip_confirmed": True,
                }]}, tax_review=tax_review)
        text = render(result)
        self.assertIn("Schedule D - GST tax", text)
        self.assertIn("4,401.60", text)
        self.assertIn("grandchild", text)
        self.assertIn("0.524", text)

    def test_render_lists_calculated_indirect_skip_allocation(self):
        result = compute(tax_year=2025, gifts={"grandchild": "100000.00"},
                         gst_allocations={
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
        })
        text = render(result)
        self.assertIn("Automatic indirect-skip allocation", text)
        self.assertIn("grandchild-trust", text)
        self.assertIn("81,000.00", text)

    def test_render_refuses_malformed_gst_part1_row(self):
        result = compute(
            tax_year=2025, gifts={"grandchild": "40000.00"},
            gst_allocations={"prior_exemption_used": "0.00",
                "all_direct_skips_reviewed": True,
                "automatic_indirect_allocations": "0.00",
                "other_transfer_allocations": "0.00",
                "other_allocations_reviewed": True, "transfers": [{
                    "item_number": 1, "donee": "grandchild", "value": "40000.00",
                    "nontaxable_portion": "19000.00", "exemption_allocated": "10000.00",
                    "direct_skip_confirmed": True,
                }]})
        result["gst"]["part1"][0] = None
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "Schedule D transfer 1")

    def test_incomplete_result_is_structured(self):
        with self.assertRaises(DiagnosticError):
            render({})

    def test_totals_must_reconcile_to_donee_rows(self):
        result = self.result()
        result["total_gifts"] = Decimal("20001.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "totals")

    def test_negative_annual_exclusion_is_refused(self):
        result = self.result()
        result["annual_exclusion"] = Decimal("-1.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "annual exclusion")

    def test_wrong_year_annual_exclusion_is_refused(self):
        result = self.result()
        result["annual_exclusion"] = Decimal("18000.00")
        with self.assertRaises(DiagnosticError) as ctx:
            render(result)
        self.assertEqual(ctx.exception.diagnostic.line, "annual exclusion")


if __name__ == "__main__":
    unittest.main()
