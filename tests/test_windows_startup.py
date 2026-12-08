import unittest
from pathlib import Path


class WindowsStartupTests(unittest.TestCase):
    def test_launcher_enforces_the_taxora_d_drive(self):
        launcher = Path(__file__).parents[1] / "Launch_Taxora.cmd"
        text = launcher.read_text(encoding="utf-8")
        self.assertIn('"%~d0"=="D:"', text)
        self.assertNotIn('"%~d0"=="P:"', text)
        self.assertIn("remain on D:", text)


if __name__ == "__main__":
    unittest.main()
