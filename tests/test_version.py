import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = ROOT / "taxora" / "__version__.py"
PYPROJECT = ROOT / "pyproject.toml"
RELEASE_NOTES = ROOT / "docs" / "release-notes.md"
LAUNCHER = ROOT / "Launch_Taxora.cmd"
SPEC = ROOT / "packaging" / "taxora-1.0.10.spec"


def _version_from_file():
    text = VERSION_FILE.read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"\s*$', text, re.MULTILINE)
    if match is None:
        raise AssertionError("taxora/__version__.py has no __version__ string")
    return match.group(1)


def _release_notes_version():
    first = RELEASE_NOTES.read_text(encoding="utf-8").splitlines()[0]
    match = re.fullmatch(r"# Taxora (\S+) release notes", first.strip())
    if match is None:
        raise AssertionError("release notes header malformed: " + first)
    return match.group(1)


class VersionTests(unittest.TestCase):
    def test_pyproject_reads_version_from_version_module(self):
        project = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]
        self.assertIn("version", project.get("dynamic", []))
        self.assertNotIn("version", project)
        dynamic = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["tool"]["setuptools"]["dynamic"]
        self.assertEqual(dynamic["version"], {"attr": "taxora.__version__.__version__"})

    def test_package_exposes_the_same_version(self):
        text = (ROOT / "taxora" / "__init__.py").read_text(encoding="utf-8")
        self.assertIn("from taxora.__version__ import __version__", text)
        self.assertNotIn('__version__ = "', text)

    def test_version_module_has_a_version(self):
        self.assertRegex(_version_from_file(), r"^\d+\.\d+\.\d+$")

    def test_release_notes_header_matches_version(self):
        self.assertEqual(_release_notes_version(), _version_from_file())

    def test_launcher_reads_version_module(self):
        self.assertIn("from taxora.__version__ import __version__", LAUNCHER.read_text(encoding="utf-8"))

    def test_spec_names_the_version_and_reads_it(self):
        self.assertTrue(SPEC.exists(), "installer spec missing")
        self.assertIn("__version__.py", SPEC.read_text(encoding="utf-8"))
        self.assertIn(_version_from_file(), SPEC.name)


if __name__ == "__main__":
    unittest.main()
