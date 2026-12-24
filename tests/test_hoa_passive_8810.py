"""Form 8810 corporate passive-credit limitation for 2025 Form 1120-H."""
from decimal import Decimal
from io import BytesIO
import unittest

from taxora.hoa_passive_8810 import (WORKSHEET1_DEDUCTIONS, WORKSHEET1_INCOME,
                                     allocate_credits, allocate_loss_worksheets, append_pdf,
                                     apply_loss_carryforward_bundle, build_loss_carryforward_bundle,
                                     apply_credit_carryforward_bundle, build_credit_carryforward_bundle,
                                     compute, compute_worksheets, validate_basis_election)


class HoaPassiveCreditLimitTests(unittest.TestCase):
    def test_worksheets_1_and_2_sum_activity_income_deductions_and_prior_losses(self):
        def activity(name, income, expense, prior):
            inc = dict.fromkeys(WORKSHEET1_INCOME, "0")
            inc["gross_receipts"] = str(income)
            ded = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0")
            ded["repairs_and_maintenance"] = str(expense)
            return dict(activity_id=name, income=inc, deductions=ded,
                        prior_unallowed_losses=str(prior), reviewed=True)

        result = compute_worksheets([activity("A", 400, 100, 50), activity("B", 300, 400, 20)])
        self.assertEqual(result["totals"], {"line1a": Decimal("700.00"),
                                            "line1b": Decimal("500.00"),
                                            "line1c": Decimal("70.00"),
                                            "line1d": Decimal("130.00")})
        self.assertEqual([(row["overall_gain"], row["overall_loss"]) for row in result["activities"]],
                         [(Decimal("250.00"), Decimal("0.00")),
                          (Decimal("0.00"), Decimal("120.00"))])

    def test_worksheets_reject_missing_or_unreviewed_source_rows(self):
        income = dict.fromkeys(WORKSHEET1_INCOME, "0")
        deductions = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0")
        row = dict(activity_id="A", income=income, deductions=deductions,
                   prior_unallowed_losses="0", reviewed=True)
        with self.assertRaisesRegex(ValueError, "income and deduction lines"):
            compute_worksheets([dict(row, deductions={})])
        with self.assertRaisesRegex(ValueError, "income and deduction lines"):
            compute_worksheets([dict(row, reviewed=False)])

    def test_worksheets_3_and_4_match_the_irs_form_8810_example(self):
        income = dict.fromkeys(WORKSHEET1_INCOME, "0")
        income.update(gross_receipts="100000", schedule_d_gains="1000", form_4797_gains="5000")
        deductions = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0")
        deductions.update(salaries_and_wages="120000", schedule_d_losses="2000",
                          form_4797_losses="2000")
        activities = [dict(activity_id="A", income=income, deductions=deductions,
                           prior_unallowed_losses="0", reviewed=True)]
        worksheets = compute_worksheets(activities)
        result = allocate_loss_worksheets(worksheets, "-18000")
        w3 = result["worksheet3"][0]
        self.assertEqual((w3["loss"], w3["ratio"], w3["unallowed"]),
                         (Decimal("18000.00"), Decimal("1"), Decimal("18000.00")))
        w4 = result["worksheet4"][0]
        self.assertEqual(w4["form1120_unallowed"], Decimal("17142.86"))
        self.assertEqual((w4["schedule_d"]["net_loss"], w4["schedule_d"]["unallowed"],
                          w4["schedule_d"]["allowed"]),
                         (Decimal("1000.00"), Decimal("857.14"), Decimal("1142.86")))
        self.assertEqual((w4["form4797"]["net_loss"], w4["form4797"]["unallowed"],
                          w4["form4797"]["allowed"]),
                         (Decimal("0.00"), Decimal("0.00"), Decimal("2000.00")))
        wages = next(row for row in w4["form1120_deductions"] if row["source"] == "salaries_and_wages")
        self.assertEqual((wages["amount"], wages["unallowed"], wages["allowed"]),
                         (Decimal("120000.00"), Decimal("17142.86"), Decimal("102857.14")))
        self.assertEqual(result["worksheet3_unallowed_total"], Decimal("18000.00"))

    def test_loss_carryforward_bundle_preserves_activity_and_return_line_for_next_year(self):
        income = dict.fromkeys(WORKSHEET1_INCOME, "0")
        income.update(gross_receipts="100000", schedule_d_gains="1000")
        deductions = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0")
        deductions.update(salaries_and_wages="120000", schedule_d_losses="2000")
        worksheet = compute_worksheets([dict(activity_id="Rental A", income=income,
                                             deductions=deductions, prior_unallowed_losses="0",
                                             reviewed=True)])
        loss_sheets = allocate_loss_worksheets(worksheet, "-18000")
        bundle = build_loss_carryforward_bundle(loss_sheets)
        self.assertEqual((bundle["source_year"], bundle["target_year"], bundle["reviewed"]),
                         (2025, 2026, True))
        carried = bundle["activities"][0]
        self.assertEqual(carried["prior_unallowed_losses"], "18000.00")
        self.assertEqual(carried["prior_unallowed_loss_lines"]["salaries_and_wages"], "17142.86")
        self.assertEqual(carried["prior_unallowed_loss_lines"]["schedule_d_losses"], "857.14")
        current = [dict(activity_id="Rental A", income=income, deductions=deductions,
                        prior_unallowed_losses="0", reviewed=True)]
        imported = apply_loss_carryforward_bundle(bundle, current, 2026)
        self.assertEqual(imported[0]["prior_unallowed_losses"], "18000.00")
        self.assertEqual(imported[0]["prior_unallowed_loss_lines"], carried["prior_unallowed_loss_lines"])
        self.assertNotIn("prior_unallowed_loss_lines", current[0])
        next_worksheets = compute_worksheets(imported)
        self.assertEqual(next_worksheets["totals"]["line1c"], Decimal("18000.00"))

    def test_loss_carryforward_bundle_rejects_wrong_year_unknown_activity_and_existing_balance(self):
        zero_lines = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0.00")
        bundle = {"schema": "taxora/hoa-form8810-loss-carryforward/1", "source_year": 2024,
                  "target_year": 2025, "reviewed": True,
                  "activities": [dict(activity_id="A", prior_unallowed_losses="0.00",
                                       prior_unallowed_loss_lines=zero_lines, reviewed=True)]}
        current = [dict(activity_id="A", prior_unallowed_losses="0", reviewed=True)]
        with self.assertRaisesRegex(ValueError, "this tax year"):
            apply_loss_carryforward_bundle(bundle, current, 2026)
        with self.assertRaisesRegex(ValueError, "match a current activity"):
            apply_loss_carryforward_bundle(bundle, [dict(activity_id="B")], 2025)
        with self.assertRaisesRegex(ValueError, "Clear existing prior loss"):
            apply_loss_carryforward_bundle(bundle, [dict(activity_id="A", prior_unallowed_losses="1")], 2025)

    def test_worksheet3_prorates_loss_between_activities_and_requires_prior_loss_classes(self):
        def activity(name, receipts, expenses, prior="0", prior_lines=None):
            income = dict.fromkeys(WORKSHEET1_INCOME, "0")
            income["gross_receipts"] = str(receipts)
            deductions = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0")
            deductions["salaries_and_wages"] = str(expenses)
            entry = dict(activity_id=name, income=income, deductions=deductions,
                         prior_unallowed_losses=str(prior), reviewed=True)
            if prior_lines is not None:
                entry["prior_unallowed_loss_lines"] = prior_lines
            return entry
        sheets = compute_worksheets([activity("A", 0, 200), activity("B", 0, 100)])
        result = allocate_loss_worksheets(sheets, "-60")
        self.assertEqual([(row["activity_id"], row["ratio"], row["unallowed"])
                          for row in result["worksheet3"]], [
            ("A", Decimal("0.6666666666666666666666666667"), Decimal("40.00")),
            ("B", Decimal("0.3333333333333333333333333333"), Decimal("20.00")),
        ])
        prior = dict.fromkeys(WORKSHEET1_DEDUCTIONS, "0")
        prior["salaries_and_wages"] = "10"
        with self.assertRaisesRegex(ValueError, "classified by return line"):
            allocate_loss_worksheets(compute_worksheets([activity("C", 0, 0, "10")]), "-10")
        resolved = compute_worksheets([activity("C", 0, 0, "10", prior)])
        self.assertEqual(allocate_loss_worksheets(resolved, "-10")["worksheet4"][0]
                         ["form1120_unallowed"], Decimal("10.00"))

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
            dict(activity_id="A", source_line="2", report_line="3", part_iv_line="1e", origin_year=2024,
                 amount="1000", reviewed=True),
            dict(activity_id="A", source_line="2", report_line="3", part_iv_line="1e", origin_year=2025,
                 amount="300", reviewed=True),
            dict(activity_id="B", source_line="2", report_line="3", part_iv_line="1e", origin_year=2025,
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

    def test_passive_credit_carryforward_preserves_vintage_and_basis_election_reduction(self):
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0", nonpassive_credits="0",
                         current_passive_credits="1500", prior_unallowed_credits="0")
        credits = [dict(activity_id="A", source_line="2", report_line="3", part_iv_line="1e", origin_year=2025,
                        amount="1500", reviewed=True)]
        allocation = allocate_credits(result, credits)
        election = validate_basis_election(
            dict(activity_id="A", source_line="2", report_line="3", origin_year=2025,
                 property_description="Solar panels", basis_reduction="500", amount="100",
                 entire_interest_disposed=True, fully_taxable_transaction=True, reviewed=True),
            allocation)
        bundle = build_credit_carryforward_bundle(allocation, basis_election=election)
        self.assertEqual((bundle["source_year"], bundle["target_year"]), (2025, 2026))
        self.assertEqual(bundle["credits"], [dict(activity_id="A", source_line="2", report_line="3",
                                                  origin_year=2025,
                                                  amount=f"{result['line8'] - Decimal('100.00'):.2f}",
                                                  part_iv_line="1e",
                                                  reviewed=True)])
        current_activities = [dict(activity_id="A")]
        current_credits = [dict(activity_id="A", source_line="2", report_line="3", origin_year=2025,
                                amount="25", reviewed=True)]
        incoming = dict(schema="taxora/hoa-form8810-credit-carryforward/1", source_year=2024,
                        target_year=2025, reviewed=True,
                        credits=[dict(activity_id="A", source_line="2", report_line="3", origin_year=2024,
                                      amount="80.00", part_iv_line="1e", reviewed=True)])
        imported = apply_credit_carryforward_bundle(incoming, current_activities, current_credits, 2025)
        self.assertEqual([row["origin_year"] for row in imported], [2025, 2024])
        self.assertEqual(imported[1]["amount"], "80.00")
        self.assertEqual(imported[1]["part_iv_line"], "1e")
        self.assertEqual(len(current_credits), 1)

    def test_passive_credit_carryforward_rejects_wrong_year_duplicates_and_unknown_activity(self):
        bundle = dict(schema="taxora/hoa-form8810-credit-carryforward/1", source_year=2024,
                      target_year=2025, reviewed=True,
                      credits=[dict(activity_id="A", source_line="2", report_line="3", origin_year=2024,
                                    amount="80", part_iv_line="1e", reviewed=True)])
        with self.assertRaisesRegex(ValueError, "target year"):
            apply_credit_carryforward_bundle(bundle, [dict(activity_id="A")], [], 2026)
        with self.assertRaisesRegex(ValueError, "match a current activity"):
            apply_credit_carryforward_bundle(bundle, [dict(activity_id="B")], [], 2025)
        existing = [dict(activity_id="A", source_line="2", report_line="3", origin_year=2024,
                         amount="80", reviewed=True)]
        with self.assertRaisesRegex(ValueError, "combined by activity"):
            apply_credit_carryforward_bundle(bundle, [dict(activity_id="A")], existing, 2025)

    def test_part_iii_basis_election_requires_eligible_disposition_and_is_bounded(self):
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0", nonpassive_credits="0",
                         current_passive_credits="1500", prior_unallowed_credits="0")
        credits = [dict(activity_id="A", source_line="2", report_line="3", origin_year=2025,
                        amount="1500", reviewed=True)]
        allocation = allocate_credits(result, credits)
        election = dict(activity_id="A", source_line="2", report_line="3", origin_year=2025,
                        property_description="Solar panels on clubhouse",
                        basis_reduction="500", amount="300", entire_interest_disposed=True,
                        fully_taxable_transaction=True, reviewed=True)
        checked = validate_basis_election(election, allocation)
        self.assertEqual((checked["amount"], checked["remaining_activity_credit_carryforward"]),
                         (Decimal("300.00"), result["line8"] - Decimal("300.00")))
        with self.assertRaisesRegex(ValueError, "entire-interest fully taxable"):
            validate_basis_election(dict(election, fully_taxable_transaction=False), allocation)
        with self.assertRaisesRegex(ValueError, "original basis reduction"):
            validate_basis_election(dict(election, amount="501"), allocation)
        with self.assertRaisesRegex(ValueError, "selected vintage's unallowed credit"):
            validate_basis_election(dict(election, basis_reduction="2000", amount="1000"), allocation)

    def test_part_iii_election_populates_and_checks_the_pinned_form(self):
        from pypdf import PdfReader, PdfWriter
        result = compute(association_type="residential", corporation_type="personal_service",
                         taxable_income="10000", tax_before_credits=Decimal("3000.00"),
                         net_passive_income="4000", net_active_income="0", nonpassive_credits="0",
                         current_passive_credits="1500", prior_unallowed_credits="0",
                         current_passive_income="4000", current_passive_deductions="0",
                         prior_unallowed_losses="0")
        credits = [dict(activity_id="A", source_line="2", report_line="3", origin_year=2025,
                        amount="1500", reviewed=True)]
        allocation = allocate_credits(result, credits)
        result["basis_election"] = validate_basis_election(
            dict(activity_id="A", source_line="2", report_line="3", origin_year=2025,
                 property_description="Solar panels on clubhouse",
                 basis_reduction="500", amount="300", entire_interest_disposed=True,
                 fully_taxable_transaction=True, reviewed=True), allocation)
        writer = PdfWriter()
        append_pdf(writer, {"name": "SYNTHETIC HOA", "ein": "00-0000000"}, result)
        buffer = BytesIO()
        writer.write(buffer)
        reader = PdfReader(BytesIO(buffer.getvalue()))
        fields = {key.rsplit(".", 1)[-1]: value.get("/V")
                  for key, value in reader.get_fields().items()}
        self.assertEqual(fields["f1_16[0]"], "A")
        self.assertEqual(fields["f1_17[0]"], "Solar panels on clubhouse")
        self.assertEqual(fields["f1_18[0]"], "")
        self.assertEqual(fields["f1_19[0]"], "300.00")
        self.assertEqual(fields["c1_1[0]"], "/1")
        widget = next(a.get_object() for a in reader.pages[0]["/Annots"]
                      if a.get_object().get("/T") == "c1_1[0]")
        self.assertEqual(widget["/AS"], "/1")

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
