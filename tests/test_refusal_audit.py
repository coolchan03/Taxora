"""Tests for the plain-refusal audit (scripts/audit_refusals.py) and its generated report."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_audit_module():
    spec = importlib.util.spec_from_file_location("audit_refusals", ROOT / "scripts" / "audit_refusals.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


audit = _load_audit_module()

FIXTURE = '''\
from taxora.diagnostics import DiagnosticError, make, refuse


class GateError(DiagnosticError):
    pass


class OtherError(ValueError):
    pass


def check(kind, k=None, message=None):
    if kind == "form_line":
        raise ValueError("Form 999 line 3 cannot exceed line 2.")
    if kind == "explicit_fix":
        raise ValueError("Form 999 line 4 is wrong. Fix: Enter line 4 from the reviewed workpaper.")
    if kind == "form_only":
        raise ValueError("Form 999 input must be reviewed.")
    if kind == "none":
        raise ValueError("something is wrong")
    if kind == "dynamic":
        raise ValueError(message)
    if kind == "runtime_line":
        raise ValueError(f"Form 999 needs line {k} in both columns.")
    if kind == "refuse":
        raise refuse("Form 999", "8", "missing", "Enter line 8.")
    if kind == "subclass":
        raise GateError(make("blocker", "Form 999", "9", "bad", "Fix line 9."))
    if kind == "other":
        raise OtherError("Form 999 line 10 is bad")
    if kind == "not_a_refusal":
        raise RuntimeError("not a refusal")
'''


class FixtureAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "taxora").mkdir()
        (self.root / "taxora" / "fixture.py").write_text(FIXTURE, encoding="utf-8")
        (self.root / "taxora" / "plain.py").write_text(
            "def f():\n    raise ValueError('plain refusal without a form')\n", encoding="utf-8"
        )
        self.result = audit.audit_repository(self.root)
        self.modules = {item.name: item for item in self.result["modules"]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_fixture_site_classification(self):
        fixture = self.modules["fixture.py"]
        self.assertTrue(fixture.imports_diagnostics)
        self.assertEqual(fixture.structured, 2)       # refuse(...) and the DiagnosticError subclass
        self.assertEqual(fixture.form_line, 3)        # literal form+line, explicit Fix, runtime line {k}
        self.assertEqual(fixture.form_only, 1)
        self.assertEqual(fixture.none, 1)
        self.assertEqual(fixture.dynamic, 1)
        self.assertEqual(fixture.other_error, 1)
        self.assertEqual(fixture.fix_hint, 1)
        self.assertEqual(fixture.plain, 6)
        self.assertEqual(fixture.total, 9)

    def test_fixture_second_module_is_plain_without_diagnostics(self):
        plain = self.modules["plain.py"]
        self.assertFalse(plain.imports_diagnostics)
        self.assertEqual((plain.structured, plain.none, plain.plain), (0, 1, 1))

    def test_fixture_totals_add_up(self):
        totals = self.result["totals"]
        modules = self.result["modules"]
        self.assertEqual(totals["modules_scanned"], 2)
        self.assertEqual(totals["modules_with_refusals"], 2)
        self.assertEqual(totals["total_sites"], 10)
        self.assertEqual(totals["structured"], 2)
        self.assertEqual(totals["plain_total"], 7)
        self.assertEqual(totals["plain_form_line"], 3)
        self.assertEqual(totals["plain_form_only"], 1)
        self.assertEqual(totals["plain_no_location"], 2)
        self.assertEqual(totals["plain_dynamic"], 1)
        self.assertEqual(totals["other_error"], 1)
        self.assertEqual(totals["total_sites"], sum(item.total for item in modules))
        self.assertEqual(totals["plain_total"], totals["plain_form_line"] + totals["plain_form_only"]
                         + totals["plain_no_location"] + totals["plain_dynamic"])
        self.assertEqual(totals["modules_without_structured"], 1)
        self.assertEqual(totals["modules_importing_diagnostics"], 1)
        self.assertIn("GateError", self.result["known_errors"])
        self.assertIn("DiagnosticError", self.result["known_errors"])

    def test_report_is_deterministic_and_lists_the_modules(self):
        first = audit.render_report(self.result)
        second = audit.render_report(audit.audit_repository(self.root))
        self.assertEqual(first, second)
        self.assertIn("## Totals (before pass -> now)", first)
        self.assertIn("`fixture.py`", first)
        self.assertIn("`plain.py`", first)
        self.assertTrue(first.endswith("\n"))

    def test_write_and_check_round_trip(self):
        output = self.root / "docs" / "REFUSAL_AUDIT.md"
        audit.write_report(self.result, output)
        self.assertTrue(audit.check_report(self.result, output))
        output.write_text("stale\n", encoding="utf-8")
        self.assertFalse(audit.check_report(self.result, output))


class RepositoryAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = audit.audit_repository(ROOT)
        cls.modules = {item.name: item for item in cls.result["modules"]}
        cls.totals = cls.result["totals"]

    def test_repository_totals_add_up(self):
        modules = self.result["modules"]
        totals = self.totals
        self.assertGreaterEqual(totals["modules_scanned"], 400)
        self.assertEqual(totals["modules_scanned"], len(modules))
        self.assertEqual(totals["modules_with_refusals"], sum(1 for item in modules if item.total > 0))
        self.assertEqual(totals["total_sites"], sum(item.total for item in modules))
        self.assertEqual(totals["total_sites"], totals["structured"] + totals["plain_total"] + totals["other_error"])
        self.assertEqual(totals["plain_total"], sum(item.plain for item in modules))
        self.assertEqual(
            totals["plain_total"],
            totals["plain_form_line"] + totals["plain_form_only"] + totals["plain_no_location"] + totals["plain_dynamic"],
        )
        self.assertEqual(totals["modules_without_structured"],
                         sum(1 for item in modules if item.plain > 0 and item.structured == 0))
        self.assertEqual(totals["modules_importing_diagnostics"],
                         sum(1 for item in modules if item.imports_diagnostics))
        self.assertGreater(totals["structured"], 100)
        self.assertGreater(totals["plain_total"], 1_000)
        self.assertIn("EICError", self.result["known_errors"])
        self.assertIn("DiagnosticError", self.result["known_errors"])

    def test_modules_are_sorted_and_plain_only_list_is_sorted(self):
        modules = self.result["modules"]
        order = [(-item.total, item.name) for item in modules]
        self.assertEqual(order, sorted(order))

    def test_converted_modules_are_structured(self):
        expected = {
            "schedule_m1.py": 1, "schedule_m2.py": 2, "schedule_m3.py": 1,
            "form1040x_amended.py": 7, "form1120x_amended.py": 13,
            "form8801_prior_year_minimum_tax.py": 13, "form8941_small_employer_health.py": 8,
            "form2441_dependent_care.py": 9, "form706_schedule_r.py": 16,
        }
        for name, count in expected.items():
            with self.subTest(module=name):
                module = self.modules[name]
                self.assertEqual(module.structured, count)
                self.assertEqual(module.plain, 0)
                self.assertEqual(module.other_error, 0)

    def test_report_is_deterministic(self):
        again = audit.audit_repository(ROOT)
        self.assertEqual(audit.render_report(self.result), audit.render_report(again))

    def test_generated_report_is_current(self):
        self.assertEqual(audit.main(["--check"]), 0,
                         "docs/REFUSAL_AUDIT.md is stale; run: python -B scripts/audit_refusals.py")

    def test_check_reports_a_stale_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            stale = Path(tmp) / "REFUSAL_AUDIT.md"
            stale.write_text("stale\n", encoding="utf-8")
            self.assertEqual(audit.main(["--check", "--output", str(stale)]), 1)
            self.assertEqual(audit.main(["--output", str(stale)]), 0)
            self.assertEqual(audit.main(["--check", "--output", str(stale)]), 0)


if __name__ == "__main__":
    unittest.main()
