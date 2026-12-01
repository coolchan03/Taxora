"""Command-line migration uses explicit paths and never switches the active client."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from taxora.storage import ClientStore

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT/"scripts/migrate_client.py"


class MigrationCliTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Migration command is not implemented.")

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", "-S", "-B", str(SCRIPT), *map(str,args)],
                              cwd=ROOT, capture_output=True, text=True, encoding="utf-8")

    def test_help_describes_synthetic_and_review_candidate_boundary(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--synthetic", result.stdout)
        self.assertIn("--check-source", result.stdout)

    def test_explicit_synthetic_flag_is_required_before_creating_files(self):
        with tempfile.TemporaryDirectory(prefix="migration-cli-",dir=ROOT/".artifacts") as folder:
            target = Path(folder)/"candidate.taxora"
            result = self.run_cli("--source",Path(folder)/"missing.taxora",
                                  "--destination",target)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(target.exists())

    def test_cli_creates_review_candidate_and_detects_later_source_edit(self):
        with tempfile.TemporaryDirectory(prefix="migration-cli-",dir=ROOT/".artifacts") as folder:
            source = Path(folder)/"source.taxora"
            target = Path(folder)/"candidate.taxora"
            with ClientStore.create(source, client_number="SYN-CLI-1", client_code="CLI",
                                    display_name="Synthetic CLI entity", entity_type="business") as legacy:
                legacy.save_draft(2024, {"amount":"123.45"}, expected_revision=0)
            before = source.read_bytes()
            result = self.run_cli("--source",source,"--destination",target,"--synthetic")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "review_candidate_created")
            self.assertTrue(report["source_check"]["unchanged"])
            self.assertEqual(report["returns"][0]["tax_year"], 2024)
            self.assertEqual(report["returns"][0]["revision"], 1)
            self.assertEqual(source.read_bytes(), before)
            check = self.run_cli("--source",source,"--destination",target,"--synthetic","--check-source")
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertEqual(json.loads(check.stdout)["status"], "source_unchanged_at_check")
            target_before = target.read_bytes()
            with ClientStore(source) as legacy:
                legacy.save_draft(2024, {"amount":"999.99"}, expected_revision=1)
            changed = self.run_cli("--source",source,"--destination",target,"--synthetic","--check-source")
            self.assertEqual(changed.returncode, 1)
            self.assertIn("MigrationConflict", changed.stderr)
            self.assertEqual(target.read_bytes(), target_before)


if __name__ == "__main__":
    unittest.main()
