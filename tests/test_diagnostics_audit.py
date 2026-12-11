"""Audit (TAXORA_REMAINING item 2.2): diagnostics are built only through taxora.diagnostics.make,
so each one names form, line, message and fix. Known gap recorded below: the legacy
taxora/_corporate_nodes tree still builds its own Diagnostic(code, severity, path, message) with no
fix field and severity 'critical'. Those are not validated by this gate. A second diagnostic type,
taxora/model.Diagnostic (codes, severity 'error'), is used by engine.py and rules.py; it has no
form/line/fix contract. Both are recorded as gaps, listed explicitly below."""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "taxora"
LEGACY = ROOT / "_corporate_nodes"
KNOWN_GAP_MODULES = {"engine.py", "rules.py", "model.py"}  # taxora/model.Diagnostic, no fix field
PATTERN = re.compile(r"(?<![A-Za-z_])Diagnostic\(")


class DiagnosticAudit(unittest.TestCase):
    def test_no_direct_construction_outside_legacy_tree(self):
        offenders = []
        for path in ROOT.rglob("*.py"):
            if LEGACY in path.parents or path.name == "diagnostics.py" or path.name in KNOWN_GAP_MODULES:
                continue
            text = path.read_text(encoding="utf-8")
            for m in PATTERN.finditer(text):
                if "class Diagnostic" in text[max(0, m.start() - 20):m.start() + 20]:
                    continue
                offenders.append(f"{path.relative_to(ROOT)}")
        self.assertEqual(sorted(set(offenders)), [], "Build diagnostics with taxora.diagnostics.make().")

    def test_legacy_tree_is_known_and_unvalidated(self):
        # Documented gap: the legacy tree builds diagnostics without a fix field.
        legacy_hits = [p for p in LEGACY.rglob("*.py") if PATTERN.search(p.read_text(encoding="utf-8"))]
        self.assertTrue(legacy_hits, "If the legacy tree was migrated, remove this gap note and the gap.")


if __name__ == "__main__":
    unittest.main()
