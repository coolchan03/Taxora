import unittest
from types import SimpleNamespace

from taxora.return_entry_screen import (EntryField, EntrySection, build_entry_screen,
                                        form1040nr_sections, form1041_sections, form1065_sections, form1120_sections, form1120h_sections, form1120s_sections, form990ez_sections, form990n_sections, form706_sections, form709_sections, package_entry_sections,
                                        personal_return_sections, form1040_chain_sections, verified_sections)
from taxora.rules import package_1120h


SECTIONS = (EntrySection("income", "Income", (
    EntryField("wages", "Wages", "Form 1040", "1a"),
    EntryField("status", "Status", "Form 1040", "1", "choice", choices=("single", "mfj")),
)),)


class ReturnEntryScreenTests(unittest.TestCase):
    def test_verified_specs_build_ready_model(self):
        model = build_entry_screen({"wages": "1200.50", "status": "single"}, tax_year=2025, sections=SECTIONS)
        self.assertTrue(model.ready)
        self.assertEqual(model.sections[0].fields[0].status, "ok")

    def test_missing_and_invalid_values_are_targeted(self):
        model = build_entry_screen({"wages": "abc", "status": "other"}, tax_year=2025, sections=SECTIONS)
        self.assertFalse(model.ready)
        self.assertEqual([d.field for d in model.diagnostics], ["wages", "status"])
        self.assertEqual(model.focus, "wages")

    def test_unverified_or_duplicate_spec_shape_is_refused(self):
        bad = (EntrySection("x", "X", (EntryField("same", "A", "Form", "1"),)),
               EntrySection("y", "Y", (EntryField("same", "B", "Form", "2"),)))
        with self.assertRaises(ValueError):
            build_entry_screen({}, tax_year=2025, sections=bad)

    def test_personal_adapter_reuses_verified_form_lines(self):
        sections = personal_return_sections()
        names = {field.name for section in sections for field in section.fields}
        self.assertIn("wages", names)
        wages = next(field for section in sections for field in section.fields if field.name == "wages")
        self.assertEqual((wages.form, wages.line), ("Form 1040", "1a"))

    def test_package_adapter_reuses_verified_1120h_lines_and_signed_input(self):
        package = package_1120h(2025)
        # The association-type checkbox has no printed line and is intentionally
        # left outside the generic line-entry adapter.
        package = SimpleNamespace(form=package.form,
                                  inputs=tuple(package.inputs[1:]))
        section = package_entry_sections(package)[0]
        gain = next(field for field in section.fields if field.name == "gain_4797")
        self.assertEqual((gain.form, gain.line), ("Form 1120-H", "6"))
        self.assertTrue(gain.allow_negative)
        model = build_entry_screen({
            "dividends": "0", "interest": "0",
            "rents": "0", "royalties": "0", "capital_gain": "0", "gain_4797": "-12.50",
            "other_income": "0", "wages": "0", "repairs": "0", "rent_expense": "0",
            "taxes": "0", "interest_expense": "0", "depreciation": "0",
            "other_deductions": "0", "tax_credits": "0", "credit_recapture": "0",
            "prior_overpayment": "0", "estimated_payments": "0", "extension_payment": "0",
            "capital_gain_credit": "0", "fuel_credit": "0", "elective_payment": "0",
            "backup_withholding": "0",
        }, tax_year=2025, sections=(section,))
        self.assertTrue(model.ready)

    def test_package_adapter_refuses_input_without_printed_line(self):
        package = SimpleNamespace(form="1120-H", inputs=(
            SimpleNamespace(name="unmapped", label="Association type", kind="choice",
                            choices=("condominium",), allow_negative=False),
        ))
        with self.assertRaises(ValueError):
            package_entry_sections(package)

    def test_form1120h_adapter_represents_checkbox_without_inventing_pdf_id(self):
        section = form1120h_sections(2025)[0]
        names = {field.name for field in section.fields}
        self.assertIn("association_type", names)
        self.assertIn("interest", names)
        checkbox = next(field for field in section.fields if field.name == "association_type")
        self.assertEqual(checkbox.line, "checkbox")
        self.assertEqual(next(field for field in section.fields if field.name == "interest").line, "2")

    def test_form1120s_adapter_reuses_verified_line_captions(self):
        section = form1120s_sections()[0]
        gross = next(field for field in section.fields if field.name == "gross_receipts")
        penalty = next(field for field in section.fields if field.name == "estimated_penalty")
        self.assertEqual((gross.form, gross.line), ("Form 1120-S", "1a"))
        self.assertEqual((penalty.form, penalty.line), ("Form 1120-S", "25"))

    def test_form1065_adapter_preserves_reviewed_loss_rules(self):
        section = form1065_sections()[0]
        loss = next(field for field in section.fields if field.name == "net_gain_4797")
        expense = next(field for field in section.fields if field.name == "salaries")
        self.assertEqual((loss.form, loss.line), ("Form 1065", "6"))
        self.assertTrue(loss.allow_negative)
        self.assertFalse(expense.allow_negative)

    def test_form1120_adapter_reuses_reviewed_page1_and_schedule_j_inputs(self):
        section = form1120_sections()[0]
        fields = {field.name: field for field in section.fields}
        self.assertEqual((fields["gross_receipts"].form, fields["gross_receipts"].line),
                         ("Form 1120", "1a"))
        self.assertEqual(fields["cost_of_goods_sold"].line, "2")
        self.assertEqual(fields["nol_deduction"].line, "29a")
        self.assertEqual(fields["credits"].line, "5a")
        self.assertEqual(fields["payments"].line, "33")

    def test_form990ez_adapter_uses_authoritative_part_i_and_ii_lines(self):
        section = form990ez_sections()[0]
        fields = {field.name: field for field in section.fields}
        self.assertEqual((fields["contributions"].form, fields["contributions"].line),
                         ("Form 990-EZ", "1"))
        self.assertEqual(fields["excess_or_deficit"].line, "18")
        self.assertTrue(fields["excess_or_deficit"].allow_negative)
        self.assertEqual(fields["net_assets"].line, "27")

    def test_form990n_adapter_exposes_reviewed_eligibility_facts(self):
        fields = {field.name: field for field in form990n_sections()[0].fields}
        self.assertEqual(fields["organization_type"].kind, "choice")
        self.assertEqual(fields["terminated"].choices, ("no", "yes"))
        self.assertEqual(fields["gross_receipts"].line, "eligibility")

    def test_form1041_adapter_uses_reviewed_page1_lines_and_entity_control(self):
        section = form1041_sections()[0]
        fields = {field.name: field for field in section.fields}
        self.assertEqual(fields["entity_type"].kind, "choice")
        self.assertEqual(fields["distribution_mode"].choices,
                         ("no_distributions", "schedule_b_required"))
        self.assertEqual(fields["distribution_mode"].line, "line 18")
        self.assertEqual(fields["interest"].line, "1")
        self.assertEqual(fields["qualified_dividends_estate"].line, "2b")
        self.assertEqual(fields["other_schedule_g_taxes"].line, "24")
        self.assertEqual(fields["schedule_d_status"].choices,
                         ("required", "not_required"))
        self.assertEqual(fields["investment_interest_deduction"].line, "4952 line 4g")
        schedule_b = form1041_sections()[1]
        self.assertEqual(schedule_b.key, "form1041_schedule_b")
        schedule_fields = {field.name: field for field in schedule_b.fields}
        self.assertEqual(schedule_fields["schedule_b_accounting_income"].line, "8")

    def test_form1040nr_adapter_exposes_ecI_split_and_reserved_controls(self):
        section = form1040nr_sections()[0]
        fields = {field.name: field for field in section.fields}
        self.assertEqual(fields["w2_wages"].line, "1a")
        self.assertEqual(fields["taxable_interest_eci"].line, "2b")
        self.assertTrue(fields["capital_gain"].allow_negative)
        self.assertEqual(fields["reserved_line_6"].line, "6")

    def test_form1040_chain_adapter_exposes_only_reviewed_calculation_inputs(self):
        section = form1040_chain_sections()[0]
        self.assertEqual(section.key, "form1040_chain")
        self.assertEqual(section.title, "Form 1040 reviewed calculation chain")
        self.assertEqual({field.name for field in section.fields}, {
            "1z", "2b", "3b", "4b", "5b", "6b", "7a", "8", "10", "12e",
            "13a", "13b", "16", "17", "19", "20", "23", "25d", "26", "27a",
            "28", "29", "30", "31",
        })
    def test_form706_adapter_reuses_verified_page_one_lines(self):
        sections = form706_sections()
        fields = {field.name: field for section in sections for field in section.fields}
        self.assertEqual((fields["gross_estate"].form, fields["gross_estate"].line),
                         ("Form 706", "1"))
        self.assertEqual(fields["taxable_estate"].line, "9e")
        self.assertEqual(fields["total_tax"].line, "12")
        self.assertEqual(fields["gross_estate_cash"].line, "1")
        self.assertEqual(sections[1].key, "form706_workpaper")
        self.assertEqual(fields["form706_gift_tax_payable"].line, "7")

    def test_form709_adapter_reuses_verified_part_two_lines(self):
        fields = {field.name: field for field in form709_sections()[0].fields}
        self.assertEqual((fields["total_gifts"].form, fields["total_gifts"].line),
                         ("Form 709", "1"))
        self.assertEqual(fields["overpayment_refund"].line, "20a")


    def test_verified_section_resolver_selects_only_supported_metadata(self):
        self.assertEqual(verified_sections("1040", 2025), personal_return_sections())
        self.assertEqual(verified_sections("1065", 2025)[0].key, "form1065")
        self.assertEqual(verified_sections("1120", 2025)[0].key, "form1120")
        self.assertEqual(verified_sections("1120-H", 2025)[0].key, "form1120h")
        self.assertEqual(verified_sections("990-EZ", 2025)[0].key, "form990ez")
        self.assertEqual(verified_sections("990-N", 2025)[0].key, "form990n")
        self.assertEqual(verified_sections("1041", 2025)[0].key, "form1041")
        self.assertEqual(verified_sections("1040-NR", 2025)[0].key, "form1040nr")
        self.assertEqual(verified_sections("706", 2025)[0].key, "form706")
        self.assertEqual(verified_sections("709", 2025)[0].key, "form709")
        with self.assertRaises(ValueError):
            verified_sections("1040", 2024)
        with self.assertRaises(ValueError):
            verified_sections("1120-H", 2023)


if __name__ == "__main__":
    unittest.main()
