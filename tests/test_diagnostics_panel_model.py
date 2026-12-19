"""Headless diagnostics panel model: sort order and jump-target resolution. Synthetic data only."""
import unittest
from types import SimpleNamespace

from taxora.diagnostics import make
from taxora.diagnostics_panel_model import (
    PanelTarget,
    activate,
    resolve_target,
    sort_diagnostics,
)


def _d(severity, form, line, message="m", fix="f"):
    return make(severity, form, line, message, fix)


class SortTests(unittest.TestCase):
    def test_blockers_come_before_warnings_then_info(self):
        items = [
            _d("info", "Form 1120-H", "1"),
            _d("warning", "Form 1120-H", "1"),
            _d("blocker", "Form 1120-H", "1"),
        ]
        self.assertEqual(
            [d.severity for d in sort_diagnostics(items)],
            ["blocker", "warning", "info"],
        )

    def test_within_severity_sorts_by_form_then_numeric_line(self):
        items = [
            _d("blocker", "Schedule E", "10"),
            _d("blocker", "Form 1120-H", "24"),
            _d("blocker", "Form 1120-H", "9"),
            _d("blocker", "Form 1120-H", "100"),
        ]
        ordered = [(d.form, d.line) for d in sort_diagnostics(items)]
        self.assertEqual(
            ordered,
            [
                ("Form 1120-H", "9"),
                ("Form 1120-H", "24"),
                ("Form 1120-H", "100"),
                ("Schedule E", "10"),
            ],
        )

    def test_sort_does_not_mutate_input_and_handles_empty(self):
        items = [_d("info", "B", "1"), _d("blocker", "A", "1")]
        original = list(items)
        sort_diagnostics(items)
        self.assertEqual(items, original)
        self.assertEqual(sort_diagnostics([]), [])

    def test_non_numeric_line_sorts_after_numeric_lines_without_error(self):
        items = [_d("warning", "F", "2a"), _d("warning", "F", "2"), _d("warning", "F", "10")]
        self.assertEqual([d.line for d in sort_diagnostics(items)], ["2", "2a", "10"])


class TargetTests(unittest.TestCase):
    def test_explicit_target_mapping_is_used(self):
        d = SimpleNamespace(severity="blocker", form="F", line="5", target={"screen": "1120-H entry", "field": "5a"})
        self.assertEqual(resolve_target(d), PanelTarget("1120-H entry", "5a"))

    def test_explicit_target_tuple_is_used(self):
        d = SimpleNamespace(severity="blocker", form="F", line="5", target=("Balance", "23g"))
        self.assertEqual(resolve_target(d), PanelTarget("Balance", "23g"))

    def test_falls_back_to_form_and_line_when_no_screen_exists(self):
        d = _d("blocker", "Schedule J", "5a")
        self.assertEqual(resolve_target(d), PanelTarget("Schedule J", "5a"))

    def test_mapped_form_and_line_resolve_to_entry_screen_field(self):
        d = _d("blocker", "Form 1120-H", "24")
        self.assertEqual(resolve_target(d), PanelTarget("1120h", "1120h:p1:24"))

    def test_adapter_diagnostic_resolves_to_screen_field(self):
        from taxora.diagnostic_adapter import from_exception
        d = from_exception(ValueError("Form 8829 line 38 cannot exceed line 37."))
        self.assertEqual(d.target.screen, "Form 8829")
        self.assertEqual(resolve_target(d), PanelTarget("8829", "8829:p1:38"))

    def test_schedule_alias_resolves_to_its_screen(self):
        d = _d("blocker", "Schedule C (Form 1040)", "8")
        self.assertEqual(resolve_target(d), PanelTarget("1040sc", "1040sc:p1:8"))
        d = _d("blocker", "Schedule C", "8")
        self.assertEqual(resolve_target(d), PanelTarget("1040sc", "1040sc:p1:8"))

    def test_unknown_line_opens_the_form_without_inventing_a_field(self):
        d = _d("blocker", "Form 1120-H", "99")
        self.assertEqual(resolve_target(d), PanelTarget("1120h", "99"))
        d = _d("blocker", "Form 1120-H", "n/a")
        self.assertEqual(resolve_target(d), PanelTarget("1120h", "form"))

    def test_unknown_form_with_no_map_fails_closed_to_plain_label(self):
        d = _d("blocker", "Form 9999", "1")
        self.assertEqual(resolve_target(d), PanelTarget("Form 9999", "1"))

    def test_explicit_workspace_field_name_stays_on_that_field(self):
        d = _d("blocker", "Form 1120-H", "24")
        d = SimpleNamespace(severity="blocker", form=d.form, line=d.line,
                            target={"screen": "1120h", "field": "1120h:p1:24"})
        self.assertEqual(resolve_target(d), PanelTarget("1120h", "1120h:p1:24"))

    def test_explicit_target_for_another_screen_is_preserved(self):
        d = SimpleNamespace(severity="blocker", form="Form 1120-H", line="5",
                            target={"screen": "hoa_1120h", "field": "gross_income"})
        self.assertEqual(resolve_target(d), PanelTarget("hoa_1120h", "gross_income"))

    def test_every_mapped_form_line_resolves_to_its_screen_and_field(self):
        from taxora.form_screens import TITLES, available_forms, sections_for
        checked = 0
        for form in available_forms():
            sections = sections_for(form)
            for section in sections:
                for field in section.fields:
                    checked += 1
                    d = _d("blocker", TITLES[form], field.line)
                    resolved = resolve_target(d)
                    matching = {f.name for sec in sections for f in sec.fields if f.line == field.line}
                    self.assertEqual(resolved.screen, form, f"{TITLES[form]} line {field.line}")
                    self.assertIn(resolved.field, matching, f"{TITLES[form]} line {field.line}")
        self.assertGreater(checked, 3000)

    def test_incomplete_explicit_target_is_refused(self):
        d = SimpleNamespace(severity="blocker", form="F", line="5", target={"screen": "", "field": "5a"})
        with self.assertRaises(ValueError):
            resolve_target(d)


class ActivateTests(unittest.TestCase):
    def test_activate_calls_navigation_with_resolved_target(self):
        calls = []
        items = sort_diagnostics([_d("warning", "Form 1120-H", "7"), _d("blocker", "Form 1120-H", "24")])
        result = activate(items, 0, lambda screen, field: calls.append((screen, field)))
        self.assertEqual(calls, [("1120h", "1120h:p1:24")])
        self.assertEqual(result, PanelTarget("1120h", "1120h:p1:24"))

    def test_activate_out_of_range_raises_and_does_not_navigate(self):
        calls = []
        with self.assertRaises(IndexError):
            activate([], 0, lambda s, f: calls.append((s, f)))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
