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

    def test_falls_back_to_form_and_line_when_no_target(self):
        d = _d("blocker", "Form 1120-H", "24")
        self.assertEqual(resolve_target(d), PanelTarget("Form 1120-H", "24"))

    def test_incomplete_explicit_target_is_refused(self):
        d = SimpleNamespace(severity="blocker", form="F", line="5", target={"screen": "", "field": "5a"})
        with self.assertRaises(ValueError):
            resolve_target(d)


class ActivateTests(unittest.TestCase):
    def test_activate_calls_navigation_with_resolved_target(self):
        calls = []
        items = sort_diagnostics([_d("warning", "Form 1120-H", "7"), _d("blocker", "Form 1120-H", "24")])
        result = activate(items, 0, lambda screen, field: calls.append((screen, field)))
        self.assertEqual(calls, [("Form 1120-H", "24")])
        self.assertEqual(result, PanelTarget("Form 1120-H", "24"))

    def test_activate_out_of_range_raises_and_does_not_navigate(self):
        calls = []
        with self.assertRaises(IndexError):
            activate([], 0, lambda s, f: calls.append((s, f)))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
