"""Audit BUG-010 guard: user-facing modules may not add new plain ValueError refusals.

The audit asks for a CI check that forbids new bare exceptions on user-facing paths. Existing
plain sites stay as a recorded baseline; a change must not raise them, and new user-facing
modules must start at zero. New refusals should use taxora.diagnostics.refuse(...) with the
form, line and a specific fix.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from audit_refusals import audit_module  # noqa: E402

# Plain ValueError refusal sites at release 1.0.10. Only lower these; never raise.
BASELINE = {
    "taxora/form_screens.py": 0,
    "taxora/form_calcs.py": 0,
    "taxora/workspace.py": 0,
    "taxora/entry_grids.py": 3,
    "taxora/print_states.py": 0,
    "taxora/entry_states.py": 0,
    "taxora/release_scope.py": 0,
    "taxora/state_registry.py": 0,
    "taxora/form_capabilities.py": 0,
    "taxora/state_coverage.py": 0,
    "web/api/taxora_web.py": 0,
    "web/api/web_clients.py": 0,
    "web/api/web_grids.py": 0,
    "web/api/web_years.py": 0,
    "web/api/web_parity.py": 0,
    "web/api/web_print.py": 0,
}


# Top-level modules still owned by other work in progress (2026-12-25). These plain sites
# are converted when those files change; the count may only go down.
RESERVED_PLAIN = {
    "taxora/entry_grids.py": 3,   # amount parser text, caught and shown as a grid note
    "taxora/diagnostics.py": 4,   # make() validates its own arguments; refuse() calls make()
}


class RefusalRatchetTests(unittest.TestCase):
    def test_plain_refusals_do_not_grow(self):
        for name, allowed in BASELINE.items():
            path = ROOT / name
            self.assertTrue(path.is_file(), f"{name} is missing")
            result = audit_module(path.read_text(encoding="utf-8"), path.name)
            self.assertLessEqual(
                result.plain, allowed,
                f"{name} has {result.plain} plain ValueError refusals; at most {allowed} are allowed. "
                "Use taxora.diagnostics.refuse(form, line, message, fix) for a new refusal.",
            )

    def test_no_plain_refusals_outside_reserved_modules(self):
        """Every converted top-level module stays at zero plain ValueError refusals (BUG-010)."""
        for path in sorted((ROOT / "taxora").glob("*.py")):
            name = f"taxora/{path.name}"
            result = audit_module(path.read_text(encoding="utf-8"), path.name)
            allowed = RESERVED_PLAIN.get(name, 0)
            self.assertLessEqual(
                result.plain, allowed,
                f"{name} has {result.plain} plain ValueError refusals; at most {allowed} are allowed. "
                "Use taxora.diagnostics.refuse(form, line, message, fix) for a refusal.",
            )


if __name__ == "__main__":
    unittest.main()
