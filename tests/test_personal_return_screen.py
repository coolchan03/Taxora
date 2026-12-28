"""Headless view model for the personal return screen. Synthetic data only."""
import json
import unittest
from unittest import mock

from taxora.diagnostics import DiagnosticError, make, refuse
from taxora.personal_return_screen import (
    DEFAULT_CHECKS,
    FIELDS,
    SECTIONS,
    build_screen,
    gather_values,
    render_text,
)


def complete_values():
    return {
        "filing_status": "single",
        "wages": "52000.00",
        "interest": "120",
        "ordinary_dividends": "0",
        "business_income": "0",
        "deduction_method": "standard",
        "itemized_total": "",
        "withholding": "6100.50",
        "estimated_payments": "0",
    }


def find_field(model, name):
    for section in model.sections:
        for field in section.fields:
            if field.name == name:
                return field
    raise KeyError(name)


class GatherValuesTests(unittest.TestCase):
    def test_missing_keys_become_blank_and_values_are_stripped(self):
        values = gather_values({"wages": "  100 ", "interest": None})
        self.assertEqual(values["wages"], "100")
        self.assertEqual(values["interest"], "")
        self.assertEqual(values["withholding"], "")

    def test_unknown_keys_are_ignored(self):
        values = gather_values({"wages": "1", "shoe_size": "9"})
        self.assertNotIn("shoe_size", values)
        self.assertEqual(set(values), set(FIELDS))

    def test_non_mapping_is_refused(self):
        with self.assertRaises(TypeError):
            gather_values(["wages"])

    def test_input_mapping_is_not_mutated(self):
        source = {"wages": " 5 "}
        gather_values(source)
        self.assertEqual(source, {"wages": " 5 "})


class CompleteReturnTests(unittest.TestCase):
    def test_complete_valid_return_is_ready_with_no_guidance(self):
        model = build_screen(complete_values())
        self.assertTrue(model.ready)
        self.assertEqual(model.guidance, ())
        self.assertIsNone(model.focus)
        self.assertTrue(all(section.status == "ok" for section in model.sections))

    def test_sections_follow_spec_order_and_titles(self):
        model = build_screen(complete_values())
        self.assertEqual([s.key for s in model.sections], [s.key for s in SECTIONS])
        self.assertEqual([s.title for s in model.sections], [s.title for s in SECTIONS])

    def test_field_values_are_reported_as_entered(self):
        model = build_screen(complete_values())
        self.assertEqual(find_field(model, "wages").value, "52000.00")
        self.assertEqual(find_field(model, "wages").form, "Form 1040")
        self.assertEqual(find_field(model, "wages").line, "1a")
        self.assertEqual(find_field(model, "wages").status, "ok")

    def test_optional_blank_field_is_empty_not_missing(self):
        model = build_screen(complete_values())
        field = find_field(model, "itemized_total")
        self.assertEqual(field.status, "empty")
        self.assertEqual(field.line, "17")

    def test_model_serializes_to_json_and_is_deterministic(self):
        first = build_screen(complete_values()).to_dict()
        second = build_screen(complete_values()).to_dict()
        self.assertEqual(first, second)
        json.dumps(first)


class MissingAndInvalidTests(unittest.TestCase):
    def test_blank_required_fields_are_blocked_with_guidance_per_field(self):
        model = build_screen({})
        self.assertFalse(model.ready)
        required = [f for f in FIELDS.values() if f.required]
        blockers = [g for g in model.guidance if g.severity == "blocker"]
        self.assertEqual(len(blockers), len(required))
        self.assertEqual(find_field(model, "wages").status, "missing")
        self.assertTrue(all(section.status == "blocked" for section in model.sections))

    def test_guidance_names_form_line_message_and_fix(self):
        model = build_screen({})
        for item in model.guidance:
            self.assertTrue(item.form.strip())
            self.assertTrue(item.line.strip())
            self.assertTrue(item.message.strip())
            self.assertTrue(item.fix.strip())

    def test_non_numeric_money_is_invalid_and_targets_its_field(self):
        values = complete_values()
        values["wages"] = "fifty thousand"
        model = build_screen(values)
        self.assertFalse(model.ready)
        self.assertEqual(find_field(model, "wages").status, "invalid")
        self.assertEqual(model.focus, "wages")
        self.assertEqual(model.guidance[0].field, "wages")

    def test_negative_money_is_refused(self):
        values = complete_values()
        values["withholding"] = "-5"
        self.assertEqual(find_field(build_screen(values), "withholding").status, "invalid")

    def test_money_with_thousands_separator_or_three_decimals_is_refused(self):
        for bad in ("1,000", "10.555", "1e3"):
            values = complete_values()
            values["wages"] = bad
            self.assertEqual(find_field(build_screen(values), "wages").status, "invalid", bad)

    def test_money_with_one_or_two_decimals_is_accepted(self):
        for good in ("10", "10.5", "10.50", "0"):
            values = complete_values()
            values["wages"] = good
            self.assertEqual(find_field(build_screen(values), "wages").status, "ok", good)

    def test_unknown_filing_status_is_invalid_with_choices_in_message(self):
        values = complete_values()
        values["filing_status"] = "widow"
        model = build_screen(values)
        field = find_field(model, "filing_status")
        self.assertEqual(field.status, "invalid")
        self.assertIn("single", model.guidance[0].message)

    def test_choice_comparison_is_exact(self):
        values = complete_values()
        values["deduction_method"] = "Standard"
        self.assertEqual(find_field(build_screen(values), "deduction_method").status, "invalid")


class DeductionCrossCheckTests(unittest.TestCase):
    def test_itemized_without_schedule_a_total_is_blocked_on_schedule_a_line_17(self):
        values = complete_values()
        values["deduction_method"] = "itemized"
        model = build_screen(values)
        self.assertFalse(model.ready)
        item = [g for g in model.guidance if g.form == "Schedule A"][0]
        self.assertEqual(item.line, "17")
        self.assertEqual(item.severity, "blocker")
        self.assertEqual(item.field, "itemized_total")
        self.assertEqual(item.section, "deductions")

    def test_itemized_with_total_is_ready(self):
        values = complete_values()
        values["deduction_method"] = "itemized"
        values["itemized_total"] = "14000"
        model = build_screen(values)
        self.assertTrue(model.ready)
        self.assertEqual(find_field(model, "itemized_total").status, "ok")

    def test_standard_with_schedule_a_total_is_only_a_warning(self):
        values = complete_values()
        values["itemized_total"] = "14000"
        model = build_screen(values)
        self.assertTrue(model.ready)
        self.assertEqual(len(model.guidance), 1)
        self.assertEqual(model.guidance[0].severity, "warning")
        self.assertEqual(find_field(model, "itemized_total").status, "warning")
        self.assertEqual(model.sections[2].status, "warning")


class ExistingDiagnosticsTests(unittest.TestCase):
    def test_diagnostic_from_existing_check_is_surfaced_unchanged(self):
        def check(values):
            return [make("warning", "Schedule 1", "3", "Business income is reviewed elsewhere.", "Review Schedule C.")]

        model = build_screen(complete_values(), checks=(check,))
        self.assertTrue(model.ready)
        item = model.guidance[0]
        self.assertEqual((item.form, item.line, item.severity), ("Schedule 1", "3", "warning"))
        self.assertEqual(item.section, "income")
        self.assertEqual(item.field, "business_income")
        self.assertEqual(find_field(model, "business_income").status, "warning")

    def test_refusal_from_existing_check_keeps_its_diagnostic(self):
        def check(values):
            raise refuse("Form 1040", "24", "Tax chain is not reviewed.", "Enter the tax on line 24.")

        model = build_screen(complete_values(), checks=(check,))
        self.assertFalse(model.ready)
        item = model.guidance[0]
        self.assertEqual((item.form, item.line), ("Form 1040", "24"))
        self.assertEqual(item.fix, "Enter the tax on line 24.")
        self.assertEqual(item.field, None)
        self.assertEqual(item.section, "general")

    def test_plain_value_error_from_a_check_becomes_a_blocker_not_a_crash(self):
        def check(values):
            raise ValueError("Unsupported state.")

        model = build_screen(complete_values(), checks=(check,))
        self.assertFalse(model.ready)
        self.assertEqual(model.guidance[0].severity, "blocker")
        self.assertIn("Unsupported state.", model.guidance[0].message)
        self.assertEqual(model.guidance[0].section, "general")

    def test_empty_value_error_message_still_yields_a_message(self):
        def check(values):
            raise ValueError("")

        model = build_screen(complete_values(), checks=(check,))
        self.assertTrue(model.guidance[0].message.strip())

    def test_checks_all_run_even_after_one_fails(self):
        calls = []

        def first(values):
            calls.append("first")
            raise ValueError("boom")

        def second(values):
            calls.append("second")
            return [make("info", "Form 1040", "1a", "Wages entered.", "No action.")]

        model = build_screen(complete_values(), checks=(first, second))
        self.assertEqual(calls, ["first", "second"])
        self.assertEqual({g.severity for g in model.guidance}, {"blocker", "info"})

    def test_checks_receive_gathered_values_not_raw_input(self):
        seen = {}

        def check(values):
            seen.update(values)
            return []

        build_screen({"wages": " 7 "}, checks=(check,))
        self.assertEqual(seen["wages"], "7")
        self.assertEqual(set(seen), set(FIELDS))

    def test_default_checks_are_the_only_built_in_checks(self):
        self.assertEqual(len(DEFAULT_CHECKS), 3)

    def test_diagnostic_error_is_caught_as_diagnostic_error_type(self):
        self.assertTrue(issubclass(DiagnosticError, ValueError))


class GuidanceOrderingTests(unittest.TestCase):
    def test_blockers_come_before_warnings_and_infos(self):
        def check(values):
            return [
                make("info", "Form 1040", "1a", "Note.", "None."),
                make("warning", "Schedule A", "17", "Warn.", "Clear it."),
                make("blocker", "Form 1040", "2b", "Stop.", "Enter it."),
            ]

        model = build_screen(complete_values(), checks=(check,))
        self.assertEqual([g.severity for g in model.guidance], ["blocker", "warning", "info"])

    def test_focus_is_the_first_targeted_guidance_item(self):
        def check(values):
            return [make("warning", "Form 1040", "1a", "Warn.", "Fix.")]

        model = build_screen(complete_values(), checks=(check,))
        self.assertEqual(model.focus, "wages")

    def test_focus_skips_untargeted_guidance(self):
        def check(values):
            return [make("blocker", "Form 1120", "5", "Other form.", "Elsewhere.")]

        model = build_screen(complete_values(), checks=(check,))
        self.assertIsNone(model.focus)
        self.assertFalse(model.ready)


class SectionStatusTests(unittest.TestCase):
    def test_section_status_is_worst_severity_within_that_section_only(self):
        values = complete_values()
        values["interest"] = "abc"
        model = build_screen(values)
        by_key = {s.key: s.status for s in model.sections}
        self.assertEqual(by_key["income"], "blocked")
        self.assertEqual(by_key["payments"], "ok")
        self.assertEqual(by_key["filing"], "ok")


class BuildScreenInputTests(unittest.TestCase):
    def test_source_mapping_is_not_mutated(self):
        source = {"wages": " 1 "}
        before = dict(source)
        build_screen(source)
        self.assertEqual(source, before)

    def test_field_table_is_consistent_with_sections(self):
        names = [f.name for s in SECTIONS for f in s.fields]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), set(FIELDS))
        locations = [(f.form, f.line) for f in FIELDS.values()]
        self.assertEqual(len(locations), len(set(locations)))

    def test_every_choice_field_declares_choices(self):
        for field in FIELDS.values():
            if field.kind == "choice":
                self.assertTrue(field.choices, field.name)
            else:
                self.assertEqual(field.kind, "money", field.name)

    def test_empty_model_for_no_checks_is_ready_only_if_all_fields_optional(self):
        model = build_screen({}, checks=())
        self.assertTrue(model.ready)
        self.assertEqual(model.guidance, ())


if __name__ == "__main__":
    unittest.main()


class RenderTextTests(unittest.TestCase):
    def test_render_text_contains_sections_fields_and_status(self):
        text = render_text(build_screen(complete_values()))
        self.assertIn("Income", text)
        self.assertIn("Wages, salaries, tips", text)
        self.assertIn("ready for review", text)

    def test_render_text_lists_guidance_for_incomplete_return(self):
        text = render_text(build_screen({}))
        self.assertIn("Guidance", text)
        self.assertIn("blocker", text)
