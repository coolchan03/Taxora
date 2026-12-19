import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "release_check.py"
spec = importlib.util.spec_from_file_location("release_check", SCRIPT)
release_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release_check)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class ReleaseCheckTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        write(self.root / "taxora" / "__version__.py", '__version__ = "1.2.3"\n')
        write(self.root / "packaging" / "taxora-1.2.3.spec", "reads __version__.py\n")
        write(self.root / "packaging" / "build_windows.ps1", "from taxora.__version__ import __version__\n")
        write(self.root / "docs" / "release-notes.md", "# Taxora 1.2.3 release notes\n")
        write(self.root / "RELEASE_NOTES.md", "# Taxora v1.2.3\n")
        write(self.root / ".github" / "workflows" / "windows-exe.yml",
              "run: packaging/build_windows.ps1\npath: .artifacts/release/Taxora-*.exe\n")
        write(self.root / "data" / "irs-2025-pdf-sha256.json", '{"f1040": "abc"}\n')

    def tearDown(self):
        self._tmp.cleanup()

    def test_repository_release_is_consistent(self):
        self.assertEqual(release_check.check_release(ROOT), [])
        self.assertEqual(release_check.main(["--root", str(ROOT)]), 0)

    def test_minimal_fixture_passes(self):
        self.assertEqual(release_check.check_release(self.root), [])
        self.assertEqual(release_check.main(["--root", str(self.root)]), 0)

    def test_version_spec_and_notes_mismatch_are_reported(self):
        write(self.root / "taxora" / "__version__.py", '__version__ = "2.0.0"\n')
        errors = release_check.check_release(self.root)
        joined = " ".join(errors)
        self.assertIn("taxora-2.0.0.spec", joined)
        self.assertIn("release-notes.md header", joined)
        self.assertIn("RELEASE_NOTES.md does not mention", joined)

    def test_workflow_pins_and_build_script_are_checked(self):
        write(self.root / ".github" / "workflows" / "windows-exe.yml", "run: echo nothing\n")
        write(self.root / "data" / "irs-2025-pdf-sha256.json", "{}\n")
        write(self.root / "packaging" / "build_windows.ps1", "write-output 'no version'\n")
        errors = " ".join(release_check.check_release(self.root))
        self.assertIn("Taxora-*.exe", errors)
        self.assertIn("build_windows.ps1", errors)
        self.assertIn("Source pin manifest is empty", errors)

    def test_missing_files_are_reported_and_main_returns_one(self):
        (self.root / "docs" / "release-notes.md").unlink()
        (self.root / ".github" / "workflows" / "windows-exe.yml").unlink()
        (self.root / "data" / "irs-2025-pdf-sha256.json").unlink()
        errors = " ".join(release_check.check_release(self.root))
        for part in ("docs/release-notes.md", "windows-exe.yml", "irs-2025-pdf-sha256.json"):
            self.assertIn(part, errors)
        self.assertEqual(release_check.main(["--root", str(self.root)]), 1)

    def test_missing_version_file_fails(self):
        (self.root / "taxora" / "__version__.py").unlink()
        errors = release_check.check_release(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("version file", errors[0])


if __name__ == "__main__":
    unittest.main()
