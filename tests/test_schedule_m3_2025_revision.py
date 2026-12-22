"""Verify the pinned 2025 Schedule M-3 (Form 1120) revision.

Checked 2026-12-22 against irs.gov/pub/irs-pdf/f1120sm3.pdf (byte-identical to the pinned
file, sha256 2e53aa4f...) and irs.gov/pub/irs-pdf/i1120sm3.pdf (sha256 0bf816d0..., Rev. June 2025).
The 2025 instructions say "For use with the December 2019 revision of Schedule M-3 (Form 1120)",
so the Rev. 12-2019 form is the correct 2025 revision. No newer 2025 form revision is published.
"""
import hashlib
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF_DIR = ROOT / "references" / "federal" / "irs" / "2025"
PIN_FILE = ROOT / "data" / "irs-2025-pdf-sha256.json"
MAP_FILE = ROOT / "data" / "pdf_field_maps" / "1120sm3-2025.json"
FORM = REF_DIR / "f1120sm3-2025.pdf"
INSTRUCTIONS = REF_DIR / "i1120sm3--2025.pdf"


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pins():
    data = json.loads(PIN_FILE.read_text(encoding="utf-8"))
    return {row["file"]: row for row in data["files"]}


class ScheduleM3Revision2025Tests(unittest.TestCase):
    def test_pin_file_lists_form_and_instructions(self):
        pins = _pins()
        self.assertEqual(pins["f1120sm3-2025.pdf"]["sha256"],
                         "2e53aa4f016b7a0d257c797421cc7ac740f4e5b1cc0596f23c774bb6beae5d57")
        self.assertEqual(pins["i1120sm3--2025.pdf"]["sha256"],
                         "0bf816d0448089bbaa68f6a4adabea4b27ab4fccb847bae99ecb03031bc04209")

    def test_field_map_pins_same_form_hash(self):
        data = json.loads(MAP_FILE.read_text(encoding="utf-8"))
        self.assertEqual(data["sha256"], _pins()["f1120sm3-2025.pdf"]["sha256"])
        self.assertEqual(data["year"], 2025)

    @unittest.skipUnless(FORM.is_file(), "needs references/federal/irs/2025/f1120sm3-2025.pdf")
    def test_reference_form_matches_pin(self):
        self.assertEqual(_sha256(FORM), _pins()["f1120sm3-2025.pdf"]["sha256"])

    @unittest.skipUnless(INSTRUCTIONS.is_file(), "needs references/federal/irs/2025/i1120sm3--2025.pdf")
    def test_reference_instructions_match_pin(self):
        self.assertEqual(_sha256(INSTRUCTIONS), _pins()["i1120sm3--2025.pdf"]["sha256"])

    @unittest.skipUnless(FORM.is_file() and shutil.which("pdftotext"), "needs the 2025 M-3 PDF and pdftotext")
    def test_form_printed_revision_is_12_2019(self):
        text = subprocess.run(["pdftotext", "-l", "1", str(FORM), "-"],
                              capture_output=True, text=True, check=True).stdout
        self.assertIn("(Rev. December 2019)", text)

    @unittest.skipUnless(INSTRUCTIONS.is_file() and shutil.which("pdftotext"),
                         "needs the 2025 M-3 instructions and pdftotext")
    def test_instructions_point_to_12_2019_form(self):
        text = subprocess.run(["pdftotext", "-l", "1", str(INSTRUCTIONS), "-"],
                              capture_output=True, text=True, check=True).stdout
        self.assertIn("December 2019 revision of Schedule M-3", text)


if __name__ == "__main__":
    unittest.main()
