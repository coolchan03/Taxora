"""Audit BUG-016: the parity matrix exists and covers all four platform columns and the main features."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "docs" / "PARITY_MATRIX.md"


class ParityMatrixTests(unittest.TestCase):
    def test_matrix_exists_with_every_platform(self):
        text = MATRIX.read_text(encoding="utf-8")
        header = next(line for line in text.splitlines() if line.startswith("| Feature |"))
        for column in ("Windows", "Web", "Android (web wrapper)", "Android (estimate)"):
            self.assertIn(column, header)

    def test_matrix_lists_present_and_missing_features(self):
        text = MATRIX.read_text(encoding="utf-8")
        for row in ("One return file per person", "Spreadsheet entry grids", "Live preview",
                    "Document reading (OCR)", "Approvals screen", "Backup with a 32-byte key file",
                    "Prior-year client rollover", "E-filing and acknowledgments"):
            self.assertIn(row, text, row)

    def test_matrix_never_claims_filing_ready(self):
        text = MATRIX.read_text(encoding="utf-8").lower()
        self.assertIn("no feature in any column makes a return filing-ready", text)
        self.assertIn("not for filing", text)


if __name__ == "__main__":
    unittest.main()
