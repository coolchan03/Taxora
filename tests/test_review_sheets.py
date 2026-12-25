"""Caption and state second-person review sheets: current, complete, and never self-approving."""
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPTION_SCRIPT = ROOT / "scripts" / "caption_review_sheet.py"
STATE_SCRIPT = ROOT / "scripts" / "state_review_sheet.py"


class CaptionReviewSheetTests(unittest.TestCase):
    def test_sheet_is_current_and_covers_every_override(self):
        result = subprocess.run([sys.executable, "-B", str(CAPTION_SCRIPT), "--check"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with (ROOT / "docs" / "caption_review_sheet.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        expected = {}
        for path in sorted((ROOT / "data" / "pdf_captions").glob("*.overrides.json")):
            captions = json.loads(path.read_text(encoding="utf-8"))["captions"]
            form = path.name.rsplit("-", 1)[0]
            for key, caption in captions.items():
                expected[(form, key)] = caption
        self.assertEqual(len(rows), len(expected))
        actual = {(row["form"], row["field_key"]): row["caption"] for row in rows}
        self.assertEqual(actual, expected)
        self.assertTrue(all(row["review_status"] in ("", "approved", "change") for row in rows))
        doc = (ROOT / "docs" / "CAPTION_REVIEW.md").read_text(encoding="utf-8")
        self.assertIn("Caption second-person review sheet (BUG-018)", doc)
        self.assertIn("never fills this in", doc)


class StateReviewSheetTests(unittest.TestCase):
    def test_sheet_is_current_with_all_jurisdictions_and_no_filing_ready_claim(self):
        result = subprocess.run([sys.executable, "-B", str(STATE_SCRIPT), "--check"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = (ROOT / "docs" / "STATE_REVIEW.md").read_text(encoding="utf-8")
        self.assertIn("**No state return is filing-ready.**", doc)
        self.assertIn("| LA | partial_unreviewed |", doc)
        self.assertIn("## Sign-off log (fill only after a second-person review)", doc)
        self.assertNotIn("filing_ready | yes", doc)
        table_rows = [line for line in doc.splitlines() if line.startswith("| ") and " | " in line
                      and line.split(" | ")[0][2:].strip() in {
                          "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN",
                          "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV",
                          "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN",
                          "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC"}]
        self.assertEqual(len(set(line.split(" | ")[0][2:].strip() for line in table_rows)), 51)


if __name__ == "__main__":
    unittest.main()
