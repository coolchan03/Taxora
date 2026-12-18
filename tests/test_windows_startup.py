import unittest
from pathlib import Path


class WindowsStartupTests(unittest.TestCase):
    def test_launcher_and_build_do_not_require_a_particular_drive(self):
        root = Path(__file__).parents[1]
        for rel in ("Launch_Taxora.cmd", "packaging/build_windows.ps1"):
            text = (root / rel).read_text(encoding="utf-8")
            self.assertNotIn("remain on D:", text, rel)
            self.assertNotIn('"%~d0"=="D:"', text, rel)

    def test_current_progress_documentation_uses_d_drive_paths(self):
        progress = Path(__file__).parents[1] / "PROGRESS.md"
        text = progress.read_text(encoding="utf-8")
        self.assertIn(r"D:\AI Projects\Taxora", text)
        self.assertIn(r"D:\AI Projects\Taxora-Workspaces", text)
        self.assertNotIn("Canonical project: `P:\\AI Projects\\Taxora`", text)

    def test_active_tooling_contains_no_legacy_p_drive_paths(self):
        root = Path(__file__).parents[1]
        paths = list((root / "scripts").rglob("*.py"))
        paths += list((root / "taxora").rglob("*.py"))
        paths += list((root / "packaging").rglob("*.ps1"))
        paths += [root / "Launch_Taxora.cmd"]
        legacy = []
        for path in paths:
            text = path.read_text(encoding="utf-8", errors="replace")
            if "P:\\AI Projects" in text or "P:/AI Projects" in text:
                legacy.append(str(path.relative_to(root)))
        self.assertEqual(legacy, [], "Active tooling contains legacy P: paths")


if __name__ == "__main__":
    unittest.main()
