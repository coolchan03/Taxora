"""Pins for the tax year 2024 federal IRS source manifest."""
import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "irs-2024-pdf-sha256.json"
REF_DIR = ROOT / "references" / "federal" / "irs" / "2024"

CORE = (
    "f1040--2024.pdf", "i1040gi--2024.pdf", "f1040s1--2024.pdf", "f1040s2--2024.pdf",
    "f1040s3--2024.pdf", "f1040sa--2024.pdf", "f1040sb--2024.pdf", "f1040sd--2024.pdf",
    "f1040sse--2024.pdf", "f1120--2024.pdf", "f1065--2024.pdf", "f1120s--2024.pdf",
    "f4562--2024.pdf", "f4797--2024.pdf", "f6251--2024.pdf", "f8889--2024.pdf",
    "f8863--2024.pdf", "f1040s8--2024.pdf", "f8949--2024.pdf", "f8995--2024.pdf",
    "f8995a--2024.pdf", "f8960--2024.pdf", "f1040nr--2024.pdf",
)


class SourcePins2024Tests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(MANIFEST.read_text())

    def test_manifest_shape_and_unique_https_urls(self):
        self.assertEqual(self.data["archive"], "federal/irs/2024")
        self.assertTrue(self.data["files"])
        names = [f["file"] for f in self.data["files"]]
        self.assertEqual(len(names), len(set(names)))
        for entry in self.data["files"]:
            self.assertRegex(entry["sha256"], r"^[0-9a-f]{64}$")
            self.assertTrue(entry["url"].startswith("https://www.irs.gov/"), entry)
            self.assertGreater(entry["bytes"], 1000, entry["file"])
        failed = [f["file"] for f in self.data["failed"]]
        self.assertFalse(set(failed) & set(names), "a failed download is pinned")

    def test_1120h_2024_pins_match_rules_module(self):
        rules = (ROOT / "taxora" / "rules.py").read_text()
        hashes = {f["file"]: f["sha256"] for f in self.data["files"]}
        for name in ("f1120h--2024.pdf", "i1120h--2024.pdf"):
            self.assertIn(name, hashes)
            self.assertIn(hashes[name], rules, name)

    def test_core_2024_forms_present(self):
        names = {f["file"] for f in self.data["files"]}
        missing = [name for name in CORE if name not in names]
        self.assertEqual(missing, [])
        self.assertIn("rp-23-34.pdf", names)

    def test_downloaded_files_match_pinned_hashes(self):
        if not REF_DIR.is_dir():
            self.skipTest("2024 reference PDFs are not present in this checkout")
        checked = 0
        for entry in self.data["files"]:
            path = REF_DIR / entry["file"]
            if not path.is_file():
                continue
            data = path.read_bytes()
            self.assertEqual(len(data), entry["bytes"], entry["file"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"], entry["file"])
            checked += 1
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main()
