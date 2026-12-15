"""Form 8810 corporate passive-credit limitation for 2025 Form 1120-H."""
from decimal import Decimal
import unittest

from taxora.hoa_passive_8810 import allocate_credits, compute


class HoaPassiveCreditLimitTests(unittest.TestCase):
    def test_form_part_i_lines_preserve_signed_net_loss(self):
        result = compute(association_type="residential", corporation_type="closely_held",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="-2000", net_active_income="0", nonpassive_credits="0",
                         current_passive_income="1000", current_passive_deductions="3000",
                         prior_unallowed_losses="0")
        self.assertEqual((result["line1a"], result["line1b"], result["line1c"], result["line1d"],
                          result["line2"], result["line3"], result["line4"]),
                         tuple(Decimal(value) for value in
                               ("1000.00", "3000.00", "0.00", "-2000.00", "0.00", "-2000.00", "1000.00")))

    def test_worksheet6_allocates_disallowed_credit_by_activity_and_form(self):
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0", nonpassive_credits="0",
                         current_passive_credits="500", prior_unallowed_credits="1000")
        rows = [
            dict(activity_id="A", source_line="2", report_line="3", origin_year=2024,
                 amount="1000", reviewed=True),
            dict(activity_id="A", source_line="2", report_line="3", origin_year=2025,
                 amount="300", reviewed=True),
            dict(activity_id="B", source_line="2", report_line="3", origin_year=2025,
                 amount="200", reviewed=True),
        ]
        allocation = allocate_credits(result, rows)
        self.assertEqual([(r["activity_id"], r["source_line"], r["report_line"],
                           r["credits"], r["unallowed"], r["allowed"])
                          for r in allocation["credits"]], [
            ("A", "2", "3", Decimal("1300.00"), Decimal("260.00"), Decimal("1040.00")),
            ("B", "2", "3", Decimal("200.00"), Decimal("40.00"), Decimal("160.00")),
        ])
        self.assertEqual(sum((r["unallowed"] for r in allocation["credits"]), Decimal("0.00")), result["line8"])
        self.assertEqual(sum((r["allowed"] for r in allocation["credits"]), Decimal("0.00")), result["line9"])
        self.assertEqual(allocation["credits"][0]["origin_years"], [2024, 2025])
        self.assertEqual([(r["activity_id"], r["origin_year"], r["unallowed"], r["allowed"])
                          for r in allocation["vintages"]], [
            ("A", 2024, Decimal("200.00"), Decimal("800.00")),
            ("A", 2025, Decimal("60.00"), Decimal("240.00")),
            ("B", 2025, Decimal("40.00"), Decimal("160.00")),
        ])

    def test_worksheet6_refuses_unreviewed_or_unreconciled_rows(self):
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0", nonpassive_credits="0",
                         current_passive_credits="500", prior_unallowed_credits="1000")
        row = dict(activity_id="A", source_line="2", report_line="3", origin_year=2025,
                   amount="500", reviewed=True)
        with self.assertRaisesRegex(ValueError, "reconcile"):
            allocate_credits(result, [row])
        with self.assertRaisesRegex(ValueError, "review"):
            allocate_credits(result, [dict(row, reviewed=False)])
        with self.assertRaisesRegex(ValueError, "source/destination"):
            allocate_credits(result, [dict(row, report_line="24")])

    def test_personal_service_corporation_uses_tax_attributable_to_passive_income(self):
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0",
                         nonpassive_credits="0")
        # Form 8810 line 7 computation: 3,000 - tax(10,000 - 4,000) = 1,200.
        self.assertEqual(result["line7"], Decimal("1200.00"))
        self.assertEqual(result["passive_tax"], Decimal("1200.00"))

    def test_lines_5_through_9_limit_current_and_prior_passive_credits(self):
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0",
                         nonpassive_credits="0", current_passive_credits="500",
                         prior_unallowed_credits="1000")
        self.assertEqual((result["line5a"], result["line5b"], result["line6"],
                          result["line7"], result["line8"], result["line9"]),
                         tuple(Decimal(x) for x in ("500.00", "1000.00", "1500.00",
                                                    "1200.00", "300.00", "1200.00")))

    def test_closely_held_corporation_adds_active_income_tax_after_other_credits(self):
        result = compute(association_type="residential", corporation_type="closely_held",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="3000",
                         nonpassive_credits="200")
        # Part I F = 3,000 - 1,800 = 1,200. Part II P =
        # (1,800 - 900) - 200 = 700. Line 7 = 1,900.
        self.assertEqual(result["passive_tax"], Decimal("1200.00"))
        self.assertEqual(result["active_tax_after_nonpassive_credits"], Decimal("700.00"))
        self.assertEqual(result["line7"], Decimal("1900.00"))

    def test_closely_held_passive_loss_reduces_active_taxable_income(self):
        result = compute(association_type="residential", corporation_type="closely_held",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="-1000", net_active_income="3000",
                         nonpassive_credits="100")
        # Part I F = 0. Part II: 3,000 - tax(10,000 - (3,000 - 1,000)) - 100 = 500.
        self.assertEqual(result["line7"], Decimal("500.00"))

    def test_timeshare_rate_and_zero_floor(self):
        result = compute(association_type="timeshare", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3200.00"),
                         net_passive_income="2000", net_active_income="0",
                         nonpassive_credits="0")
        self.assertEqual(result["line7"], Decimal("640.00"))
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="0", net_active_income="0",
                         nonpassive_credits="0")
        self.assertEqual(result["line7"], Decimal("0.00"))

    def test_entire_activity_disposition_loss_reduces_attributable_passive_income(self):
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0",
                         nonpassive_credits="0", disposition_loss="4000")
        self.assertEqual(result["line7"], Decimal("0.00"))

    def test_closely_held_disposition_loss_equal_to_net_income_on_line3_zeros_line7(self):
        result = compute(association_type="residential", corporation_type="closely_held",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="3000",
                         nonpassive_credits="0", current_passive_credits="500",
                         disposition_loss="7000")
        self.assertEqual((result["line7"], result["line8"], result["line9"]),
                         (Decimal("0.00"), Decimal("500.00"), Decimal("0.00")))

    def test_refuses_missing_entity_eligibility_and_inconsistent_tax(self):
        values = dict(association_type="residential", corporation_type="closely_held",
                      taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                      net_passive_income="4000", net_active_income="3000",
                      nonpassive_credits="200")
        for changes, message in (({"corporation_type": "other"}, "only to a personal service"),
                                 ({"tax_before_credits": Decimal("2999")}, "reconcile"),
                                 ({"association_type": "unknown"}, "association type")):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, message):
                compute(**(values | changes))
        with self.assertRaisesRegex(ValueError, "net active income"):
            compute(**(values | {"corporation_type": "personal_service"}))

    def test_result_exposes_hash_pinned_sources(self):
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0",
                         nonpassive_credits="0")
        self.assertEqual([source.sha256 for source in result["sources"]], [
            "54c7216971125a9108298f5ac6d6cc5ee438593471c33a3e01ac25a5d1bc0c98",
            "f96c40cfc833011eff70802e9caa7917f648221ecdbd4a04aa97584794d7d8f1",
        ])


if __name__ == "__main__":
    unittest.main()
