import re
import unittest
from pathlib import Path

from taxora.__version__ import __version__


class ReleasePackagingTests(unittest.TestCase):
    def test_build_script_is_d_guarded_and_versioned(self):
        root = Path(__file__).parents[1]
        script = (root / "packaging" / "build_windows.ps1").read_text(encoding="utf-8")
        self.assertIn('Drive.Name -ne "D"', script)
        self.assertIn("Taxora-$Version.exe", script)
        self.assertIn('taxora-{0}.spec" -f $Version', script)
        self.assertIn("pyinstaller", script)

    def test_version_is_release_shaped_and_spec_reads_it(self):
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+$")
        spec = (Path(__file__).parents[1] / "packaging" / "taxora-0.1.0.spec").read_text(encoding="utf-8")
        self.assertIn("taxora/__version__.py", spec)
        self.assertIn('name=f"Taxora-{VERSION}"', spec)
