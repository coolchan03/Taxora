import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from taxora.review_return import review


def sample(year):
    return Path(__file__).resolve().parents[1] / "examples" / f"review-{year}-synthetic.json"


@patch.dict(os.environ, {"TAXORA_STATES":"1"})
class ReviewTests(unittest.TestCase):
    def run_file(self, year, code=0):
        p = subprocess.run([sys.executable, "-B", "-m", "taxora.review_return", str(sample(year))],
                           capture_output=True, text=True, cwd=sample(year).parents[1])
        self.assertEqual(p.returncode, code, p.stderr)
        return json.loads(p.stdout)

    def test_de(self):
        r = self.run_file(2025)
        self.assertEqual(r["states"]["DE PIT-RES"]["result"]["4"], "50600")
        self.assertEqual(r["transfers"][0]["amount"], "50000.00")
        self.assertFalse(r["can_file"] or r["can_finalize"] or r["can_efile"])

    def test_federal(self):
        r = self.run_file(2026)["federal"]
        self.assertEqual(r["form1040"]["15"], "33500.00")
        self.assertIn("Provisional", r["qbi_warning"])

    def test_disabled(self):
        with patch.dict(os.environ, {"TAXORA_STATES":"0"}):
            self.assertEqual(self.run_file(2025, 1)["status"], "blocked")

    def test_conflicts(self):
        data = json.loads(sample(2025).read_text())
        review(data)
        de = data["state_returns"]["DE PIT-RES"]
        self.assertNotIn("federal_agi", de)
        de["federal_agi"] = "49000"
        with self.assertRaises(ValueError):
            review(data)
        de["filing_status"] = "2"
        del de["federal_agi"]
        with self.assertRaises(ValueError):
            review(data)
